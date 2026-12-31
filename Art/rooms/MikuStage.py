"""A stage with the lights up and nobody on it yet. Homage, for Ceri, to a certain teal-haired singer:
two ribbons, one leek, and the number thirty-nine."""
import math
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "lib"), str(HERE / "MikuStage")]
import bmesh
import desk
import furniture as f
from kit import Room, mix, place, rgb
from mathutils import Matrix, Vector, noise
from mathutils.geometry import delaunay_2d_cdt
from shell import along, shell

r = Room("MikuStage", seed=39, tidy=True)
rng = r.random
TEAL, PINK = "#39c5bb", "#e12885"
# The pictures are made by MikuStage/make_textures.py.
r.mat("hall", "#3d566c", tex="hall_brick", tile=1.8, gloss=.34, relief=.75)
r.mat("wall_paint", "#ffffff", tex="hall_brick", tile=1.8, gloss=.42, relief=.75, covers=True)  # On the brick; its colours are in the points.
r.mat("hall_roof", "#24323f", tex="skim", tile=3, gloss=.2)
r.mat("hall_floor", "#f4fbff", tex="club_floor", tile=2.8, gloss=.55, relief=.8)
r.mat("stage_black", "#232b36", gloss=.75)
r.mat("stage_ply", "#ffffff", tex="stage_ply", tile=2.44, gloss=.5, relief=.7)
r.mat("stage_side", "#1a2029", tex="cloth", tile=.6, gloss=.2)
r.mat("baffle", (2.2, 2.2, 2.2), tex="cloth", tile=.5, gloss=.08, wrap=.4)
r.mat("foam", "#ffffff", tex="wedge_foam", gloss=.05, relief=.9)
r.mat("cab", "#ffffff", tex="warnex", tile=.8, gloss=.34, relief=.6)
r.mat("punched", "#ffffff", tex="punched", tile=.064, metal=.3, gloss=.42, relief=.7)
r.mat("edging", "#a9b1b6", metal=.9, gloss=.5)
r.mat("duct", "#76858f", tex="skim", tile=1.2, metal=.65, gloss=.42)
r.mat("gaffer", "#1b1e22", tex="cloth", tile=.12, gloss=.16)
r.mat("tape_white", "#d3d2c6", tex="cloth", tile=.12, gloss=.14)
r.mat("tape_teal", "#2c9f98", tex="cloth", tile=.12, gloss=.16)
r.mat("tape_pink", "#c4397a", tex="cloth", tile=.12, gloss=.16)
r.mat("line_paint", "#b9a24c", tex="cloth", tile=.3, gloss=.2)
r.mat("gig_paper", "#ffffff", tex="gig_paper_x", gloss=.2, twosided=True)
r.mat("desk_top", "#ffffff", tex="desk_x", gloss=.35, glow="#ffffff", power=.8, glowtex="desk_glow_x")
r.mat("ramp_lid", "#9a7d36", tex="skim", tile=.7, gloss=.3)
r.mat("tile_glass", "#1a3c3e", tex="dance_tile", gloss=.9, relief=.35, glow="#0d5550", power=1.5)
r.mat("tile_pink", "#3e1630", tex="dance_tile", gloss=.9, relief=.35, glow="#5e1038", power=1.5)
r.mat("meter_teal", "#0d3a38", tex="meter", gloss=.6, glow="#4ff0e2", power=1.0)
r.mat("meter_pink", "#3a0d22", tex="meter", gloss=.6, glow="#ff4f9f", power=1.0)
r.mat("sign_face", "#0c3b3c", gloss=.7, glow="#2bb9ae", power=.55)
r.mat("sign_tube", "#7fd8d2", gloss=.8, glow="#a6fff6", power=.95)
r.mat("neon_teal", "#0d3a38", glow="#4ff0e2", power=1.0)
r.mat("neon_pink", "#3a0d22", glow="#ff4f9f", power=1.0)
r.mat("ribbon_teal", "#39c5bb", gloss=.55, wrap=.7, twosided=True, glow="#0c4a46", power=.6)
r.mat("tie", "#d8246f", gloss=.5, glow="#6a0a30", power=.4)
r.mat("leek", "#ffffff", gloss=.45, wrap=.5)
r.mat("leek_leaf", "#ffffff", gloss=.35, wrap=.6, twosided=True)
r.mat("truss", "#8b959b", metal=.85, gloss=.55)
r.mat("chrome", "#dfe5e8", metal=1, gloss=.9)
r.mat("tolex", "#14171b", tex="cloth", tile=.25, gloss=.3)
r.mat("grille", (1.9, 1.95, 2.0), tex="punched", tile=.021, metal=.55, gloss=.45, relief=.7)
r.mat("can", "#ffffff", tex="can_x", metal=.35, gloss=.8)
r.mat("tape", "#ffffff", tex="cloth", tile=.12, gloss=.16)
r.mat("lacquer", "#ffffff", metal=.3, gloss=.86)
r.mat("cone", "#23282e", gloss=.45)
r.mat("rubber", "#0c0d0f", gloss=.3)
r.mat("cable", "#101215", gloss=.45)
r.mat("housing", "#1b1f25", gloss=.5)
r.mat("cymbal", "#e0b95c", tex="cymbal_x", metal=.95, gloss=.68, relief=.6)
r.mat("skin", "#eef2f0", tex="drum_skin_x", gloss=.25)
r.mat("shell_teal", "#1fa79f", gloss=.88, metal=.35)
r.mat("shell_pink", "#d8246f", gloss=.88, metal=.2)
r.mat("shell_night", "#0a1416", gloss=.9)
r.mat("burst", "#ffffff", gloss=.92)
r.mat("pearl", "#8fa3a3", tex="marble_white", tile=.16, gloss=.88)
r.mat("maple", "#c9a071", tex="wood", tile=.6, gloss=.55)
r.mat("rosewood", "#3a2620", tex="wood", tile=.4, gloss=.35)
r.mat("key_white", "#f3f4ee", gloss=.8)
r.mat("screen_lit", "#06201f", gloss=.9, glow="#2fbfb4", power=.7)
r.mat("amp_cloth", "#ffffff", tex="amp_cloth", tile=.09, gloss=.08, relief=.5)
r.mat("beam", shader="Beam", props={"_Color": "#4fe8dc*0.30"})
r.mat("beam_pink", shader="Beam", props={"_Color": "#ff5fa8*0.30"})

plan = [(4.4, 0), (7.6, 3.6), (7.2, 11.6), (4.0, 14.4), (-4.4, 14.1), (-7.4, 11.0), (-7.0, 3.2), (-4.0, 0)]
h = lambda x, z: 7.4 - .05 * x * x * .35 + .06 * z
shell(r, plan, h, "hall", "hall_floor", "hall_roof", skirting="stage_black", floor=False)
r.doorframe("stage_black", "neon_teal")
SZ, SH = 9.3, .85
TOP = SH + .026  # On the lit tiles.
V = Vector


def frame(at, rot=(0, 0, 0)):
    """A place to build in: q(x, y, z) is a point of it."""
    m = place(at, rot)
    return m, lambda *v: tuple(m @ V(v))


def turn(p, m, rot=(0, 0, 0)):
    """The rotation, as three angles, of something turned by rot inside the frame m."""
    b = (m.to_3x3().normalized() @ place((0, 0, 0), rot).to_3x3())
    x = math.asin(max(-1, min(1, -b[1][2])))
    return tuple(math.degrees(a) for a in (x, math.atan2(b[0][2], b[2][2]), math.atan2(b[1][0], b[1][1])))


def bolt(p, at, rot, k=1.0, mat="chrome"):
    p.lathe([(.009 * k, 0), (.0085 * k, .006 * k), (0, .0066 * k)], at, mat, 6, rot, caps=False)


def eased(pts, tol=.0011):
    """The points of a line that bends as a lead does: through these, never overshooting where they are uneven, with more
    of its own where it turns and none where it is straight."""
    pts = [V(q) for q in pts]
    pts = [q for i, q in enumerate(pts) if not i or (q - pts[i - 1]).length > 1e-5]
    ring = len(pts) > 3 and (pts[0] - pts[-1]).length < 1e-5
    line = [pts[-2] if ring else pts[0] * 2 - pts[1]] + pts + [pts[1] if ring else pts[-1] * 2 - pts[-2]]
    out = []
    for p0, p1, p2, p3 in zip(line, line[1:], line[2:], line[3:]):
        t0, t1 = 0, max(1e-4, (p1 - p0).length ** .5)
        t2 = t1 + max(1e-4, (p2 - p1).length ** .5)
        t3 = t2 + max(1e-4, (p3 - p2).length ** .5)
        for k in range(20):
            t = t1 + (t2 - t1) * k / 20
            a = p0 * ((t1 - t) / (t1 - t0)) + p1 * ((t - t0) / (t1 - t0))
            b = p1 * ((t2 - t) / (t2 - t1)) + p2 * ((t - t1) / (t2 - t1))
            c = p2 * ((t3 - t) / (t3 - t2)) + p3 * ((t - t2) / (t3 - t2))
            a, b = a * ((t2 - t) / (t2 - t0)) + b * ((t - t0) / (t2 - t0)), b * ((t3 - t) / (t3 - t1)) + c * ((t - t1) / (t3 - t1))
            out.append(a * ((t2 - t) / (t2 - t1)) + b * ((t - t1) / (t2 - t1)))
    out.append(pts[-1])
    keep, todo = {0, len(out) - 1}, [(0, len(out) - 1)]
    if ring:
        keep.add(len(out) // 2)
        todo = [(0, len(out) // 2), (len(out) // 2, len(out) - 1)]
    while todo:
        i, j = todo.pop()
        d = out[j] - out[i]
        far, at = 0, None
        for k in range(i + 1, j):
            e = out[k] - out[i]
            off = (e - d * max(0, min(1, e.dot(d) / max(1e-12, d.length_squared)))).length
            if off > far:
                far, at = off, k
        if far > tol:
            keep.add(at)
            todo += [(i, at), (at, j)]
    return [out[k] for k in sorted(keep)]


def rope(p, pts, rad=.0045, mat="cable", steps=5, seg=5, tol=.0011):
    p.tube(eased(pts, tol), rad, mat, seg=seg, _smooth=True)


def strip(p, rings, mat, closed=True, caps=False, inside=False, **kw):
    """A skin over rings of points, facing out from their middles, or in."""
    b = bmesh.new()
    vs = [[b.verts.new(q) for q in ring] for ring in rings]
    n = len(vs[0])
    way = 0
    for ring, lo, hi in zip(rings, vs, vs[1:]):
        mid = sum((V(q) for q in ring), V()) / n
        for i in range(n if closed else n - 1):
            f_ = b.faces.new([lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]])
            f_.normal_update()
            way += f_.normal.dot(f_.calc_center_median() - mid) * f_.calc_area()
    if caps:
        b.faces.new(vs[0][::-1])
        b.faces.new(vs[-1])
    if (way < 0) != inside:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    return p._take(b, mat, Matrix(), **kw)


def cut_up(outline, holes):
    """A board of (x, y) with holes through it: its points, and its triangles, anticlockwise."""
    spots, seams = [], []
    for loop in [outline] + holes:
        base = len(spots)
        spots += [V(q) for q in loop]
        seams += [(base + i, base + (i + 1) % len(loop)) for i in range(len(loop))]

    def within(c, loop):
        odd = False
        for a, b in zip(loop, loop[1:] + loop[:1]):
            if (a[1] > c[1]) != (b[1] > c[1]) and c[0] < (b[0] - a[0]) * (c[1] - a[1]) / (b[1] - a[1]) + a[0]:
                odd = not odd
        return odd
    out, _, tris, *_ = delaunay_2d_cdt(spots, seams, [], 0, 1e-6)
    kept = []
    for tri in tris:
        a, b, c_ = (out[i] for i in tri)
        c = (a + b + c_) / 3
        if within(c, outline) and not any(within(c, hole) for hole in holes):
            kept.append(tri if (b - a).cross(c_ - a) > 0 else tri[::-1])
    return out, kept


def flat(p, outline, holes, m, mat, z=0.0, **kw):
    """That board, facing +z of the frame m."""
    out, tris = cut_up(outline, holes)
    b = bmesh.new()
    vs = [b.verts.new((v.x, v.y, z)) for v in out]
    for tri in tris:
        b.faces.new([vs[i] for i in tri])
    for v in [v for v in vs if not v.link_faces]:
        b.verts.remove(v)
    p._take(b, mat, m, smooth=False, **kw)


def rounded(w, hh, rad, n=2, at=(0, 0)):
    """An oblong with round corners, anticlockwise."""
    return [(at[0] + cx * (w / 2 - rad) + rad * math.cos(math.radians(a0 + 90 * i / n)), at[1] + cy * (hh / 2 - rad) + rad * math.sin(math.radians(a0 + 90 * i / n)))
            for cx, cy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for i in range(n + 1)]


def cabinet(p, m, size, mat, lip=.022, deep=.035, bevel=.012, open_=True, cuts=()):
    """A box standing on y=0 of the frame m, its front let in behind a lip. cuts: holes in its sides, as (which side, y, z, wide, high)."""
    w, hh, d = size
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1)
    for v in b.verts:
        v.co = V((v.co.x * w, (v.co.y + .5) * hh, v.co.z * d))
    even = b.faces.layers.int.new("flat")
    for f_ in b.faces:
        f_[even] = 1
    for f_ in bmesh.ops.bevel(b, geom=b.edges[:], offset=bevel, segments=2, profile=.6, affect="EDGES")["faces"]:
        f_[even] = 2
    b.normal_update()
    for sx in {c[0] for c in cuts}:
        side = max(b.faces, key=lambda f_: f_.calc_area() * (f_.normal.x * sx > .99))
        x = side.verts[0].co.x
        known = {(round(v.co.z, 5), round(v.co.y, 5)): v for v in side.verts}
        out, tris = cut_up([(v.co.z, v.co.y) for v in side.verts], [rounded(w_, h_, .018, at=(z, y)) for s_, y, z, w_, h_ in cuts if s_ == sx])
        b.faces.remove(side)
        vs = [known.get((round(q.x, 5), round(q.y, 5))) or b.verts.new((x, q.y, q.x)) for q in out]
        for tri in tris:
            f_ = b.faces.new([vs[i] for i in tri])
            f_.normal_update()
            if f_.normal.x * sx < 0:
                f_.normal_flip()
            f_[even] = 1
        for v in [v for v in vs if not v.link_faces]:
            b.verts.remove(v)
    b.normal_update()
    face = max(b.faces, key=lambda f_: f_.calc_area() * (f_.normal.z > .99))
    bmesh.ops.inset_region(b, faces=[face], thickness=lip)
    face = max(b.faces, key=lambda f_: f_.calc_area() * (f_.normal.z > .99))
    new = bmesh.ops.extrude_face_region(b, geom=[face])
    bmesh.ops.translate(b, vec=(0, 0, -deep), verts=[g for g in new["geom"] if isinstance(g, bmesh.types.BMVert)])
    if face.is_valid:
        bmesh.ops.delete(b, geom=[face], context="FACES_ONLY")
    if open_:
        bmesh.ops.delete(b, geom=[g for g in new["geom"] if isinstance(g, bmesh.types.BMFace)], context="FACES_ONLY")
    for f_ in b.faces:
        if f_[even] != 2:
            f_[even] = 1
    p._take(b, mat, m)
    return w - 2 * (lip + bevel), hh - 2 * (lip + bevel), d / 2 - deep


ring_ = lambda cx, cy, rad, n: [(cx + rad * math.cos(2 * math.pi * i / n), cy + rad * math.sin(2 * math.pi * i / n)) for i in range(n)]
box_ = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def stud(p, at, rot, R=.0045, mat="chrome"):
    """The head of a rivet."""
    p.lathe([(R, -.0004), (R * .7, R * .45), (0, R * .6)], at, mat, 5, rot, caps=False)


def corner_(p, m, at, way, L=.042, mat="edging", ball=.40):
    """Pressed steel on the corner of a box: three legs, one round each way, and a ball where they meet. at is the corner in
    the frame m, way which way it points, as three signs."""
    t = .0026
    ax = [V((way[0], 0, 0)), V((0, way[1], 0)), V((0, 0, way[2]))]
    at = V(at)
    b = bmesh.new()
    for i in range(3):
        n, a, c = ax[i], -ax[(i + 1) % 3], -ax[(i + 2) % 3]
        arc_ = [(L * math.cos(math.radians(22.5 * k)) ** .75, L * math.sin(math.radians(22.5 * k)) ** .75) for k in range(5)]
        arc_[0], arc_[-1] = (L, -t), (-t, L)
        hi = [at + n * t + a * u + c * v for u, v in [(-t, -t)] + arc_]
        lo = [q - n * (t + .0012) for q in hi[1:]]
        faces = [(hi, n)] + [([hi[k + 1], hi[k + 2], lo[k + 1], lo[k]], (hi[k + 1] + hi[k + 2]) / 2 - at) for k in range(4)]
        for pts, out in faces:
            f_ = b.faces.new([b.verts.new(q) for q in pts])
            f_.normal_update()
            if f_.normal.dot(out) < 0:
                f_.normal_flip()
    bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1e-5)
    p._take(b, mat, m)
    if ball:
        c = at - (ax[0] + ax[1] + ax[2]) * L * ball * .46
        p.ball(L * ball, tuple(m @ c), mat, (1, 1, 1), 10 if ball > .4 else 8, turn(p, m, (0, 45, 0)), soft_to=60)


def dish(p, m, outer, inner, deep, mat, rad=.018):
    """A pressed plate let into a hole in a panel, which is z = 0 of m: a rim that lies on it, and a tray behind. The hole
    is inner."""
    rows = [(outer[0], outer[1], rad + .006, -.0004), (outer[0] - .001, outer[1] - .001, rad + .006, .0022), (inner[0] - .003, inner[1] - .003, rad, .0022), (inner[0] - .016, inner[1] - .016, rad * .6, -deep)]
    b = bmesh.new()
    vs = [[b.verts.new((x, y, z)) for x, y in rounded(w, hh, k)] for w, hh, k, z in rows]
    n = len(vs[0])
    for lo, hi in zip(vs, vs[1:]):
        for i in range(n):
            j = (i + 1) % n
            b.faces.new([lo[i], lo[j], hi[j], hi[i]])
    b.faces.new(vs[-1])
    p._take(b, mat, m)


GRIP = (.156, .092)  # The hole that a handle wants.


def grip_(p, m, k=1.0, mat="housing"):
    """A handle in a dish: a bail on a spring, with rubber on it, lying back in its hole."""
    dish(p, m, (.206 * k, .140 * k), (GRIP[0] * k, GRIP[1] * k), .022 * k, mat)
    p.tube([m @ V((x * k, y * k, z * k)) for x, y, z in ((-.069, .016, -.008), (-.060, -.004, .004), (.060, -.004, .004), (.069, .016, -.008))], .0045 * k, "chrome", seg=6, caps=False)
    p.tube([m @ V((x * k, -.004 * k, .004 * k)) for x in (-.050, .050)], .0098 * k, "rubber", seg=8)
    for x, y in ((-.089, -.055), (.089, -.055), (.089, .055), (-.089, .055)):
        stud(p, tuple(m @ V((x * k, y * k, .0022))), turn(p, m, (90, 0, 0)), .0046)


# To the height of a shoulder it is painted darker, where people lean.
lw = r.part("wall_foot", lm=.8)
for i, a in enumerate(plan):
    b_ = plan[(i + 1) % 8]
    total = math.dist(a, b_)
    x, z, yaw = along(a, b_, 0)
    for s0, s1 in ((0, 4.0 - .94), (4.0 + .94, total)) if i == 7 else ((0, total),):
        rows = [(s0, 0), (s1, 0)] + [(s1 + (s0 - s1) * k / 12, .985 + .004 * math.sin(k * 2.7 + i)) for k in range(13)]
        lw.plate(rows, .008, (x, 0, z), "wall_paint", (0, yaw, 0), colour="#27343f")
# Over the panels three ribbons of paint go round the hall, low by the door, and swing up on their way to the stage. They are
# on the brick, so every course goes on through them, and thin where somebody ran out.
SIDES = ((1, ((0, 1), (1, 1), (2, 1), (3, 1))), (-1, ((6, -1), (5, -1), (4, -1), (3, -1))))
for side, walls_ in SIDES:
    run, all_ = 0, sum(math.dist(plan[i], plan[i + 1]) for i, _ in walls_[:3]) + 1.35
    for i, way in walls_:
        a, b_ = plan[i], plan[i + 1]
        whole = math.dist(a, b_)
        long_ = min(whole, all_ - run)
        n_ = max(4, round(long_ / .36))
        x, z, yaw = along(a, b_, 0)
        for k, tone in enumerate(("#1f8784", "#97305f", "#9dbcbb")):
            pts, faces = [], []
            for j in range(n_ + 1):
                d = long_ * j / n_
                t = (run + d) / all_
                mid = 4.42 + .62 * t ** 1.6 + (.10 + .34 * t) * math.sin((run + d) * 1.02 + side * .9) + (k - 1) * (.235 + .085 * math.sin((run + d) * .63 + side))
                half = (.062 + .024 * math.sin((run + d) * .8 + k * 2.1)) * min(1, (run + d) / 1.4 + .02, (all_ - run - d) / 1.2 + .02) ** .7
                s = d if way > 0 else whole - d
                for e in (-1, 1):
                    q = (s, mid + e * half, .004)
                    pts.append(q)
            for j in range(n_):
                f_ = [j * 2, j * 2 + 1, j * 2 + 3, j * 2 + 2]
                faces.append(f_ if way < 0 else f_[::-1])
            tone_ = rgb(tone)
            lw.mesh(pts, faces, "wall_paint", (x, 0, z), (0, yaw, 0), closed=False,
                    colour=lambda co, tone_=tone_, k=k: tuple(c * (.80 + .34 * noise.noise(V((co.x * .9, co.y * 2.6, co.z * .9 + k * 5)))) for c in tone_))
        run += long_

# The floor: boards laid not quite square to the stage. They are worn pale where everybody walks, and black where nobody does.
WALKS = [((0, .3), (0, 5.6), .9, .55), ((0, 5.4), (-3.2, 7.2), .8, .5), ((-3.2, 7.0), (-3.9, 8.2), .7, .6), ((0, 5.4), (3.0, 6.6), .9, .42), ((.2, 2.6), (3.9, 5.2), .7, .42),
         ((.2, 2.6), (3.0, 3.0), .6, .35), ((-.2, 2.8), (-3.9, 4.2), .7, .40), ((-3.3, 7.0), (3.3, 7.0), .5, .30), ((3.9, 5.2), (6.4, 3.6), .6, .28)]


def trodden(co):
    """How the floor is, there: paint gone thin on the way to things, dirt along the walls."""
    q = V((co.x, co.z))
    worn = 0
    for a, b_, wide, much in WALKS:
        a, b_ = V(a), V(b_)
        t = max(0, min(1, (q - a).dot(b_ - a) / (b_ - a).length_squared))
        d = (q - a.lerp(b_, t)).length + .22 * noise.noise(V((co.x * 1.1, co.z * 1.1, 3)))
        worn = max(worn, much * max(0, 1 - max(0, d) / (wide * 1.7)) ** 1.2)
    edge = min((q - (V(a) + (V(b_) - V(a)) * max(0, min(1, (q - V(a)).dot(V(b_) - V(a)) / (V(b_) - V(a)).length_squared)))).length for a, b_ in zip(plan, plan[1:]))
    tone = .74 + .16 * noise.noise(V((co.x * .45, co.z * .45, 9))) + worn - .26 * math.exp(-edge / .28)
    return (tone * (1 + .05 * worn), tone, tone * (1 - .07 * worn))


fl = r.part("floor", solid=True)
b = bmesh.new()
b.faces.new([b.verts.new((x, 0, z)) for x, z in plan][::-1])
for axis, lo, hi in ((0, -7.6, 7.6), (2, 0, 14.4)):
    k = lo + .54
    while k < hi:
        no = [0, 0, 0]
        no[axis] = 1
        bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=[k if q == axis else 0 for q in range(3)], plane_no=no)
        k += .54
b.normal_update()
if b.faces[:][0].normal.y < 0:
    bmesh.ops.reverse_faces(b, faces=b.faces[:])
FC, FS = math.cos(math.radians(3.5)), math.sin(math.radians(3.5))
fl._take(b, "hall_floor", Matrix(), smooth=False, colour=trodden, uv_all=lambda co: (co.x * FC + co.z * FS, co.z * FC - co.x * FS))
fl.prism(plan, .18, (0, -.20, 0), "stage_black")

# Between the battens on the long walls: wadding in a cloth, stretched on a frame, or tiles of foam that somebody
# glued up later, or it would ring like a bucket. Two of the tiles have let go.
bf = r.part("baffles")
fm_part = r.part("foam_tiles", lm=.6)
own = random.Random(60)
gone = {(1, 2, 1, 2), (5, 2, 0, 3), (5, 2, 1, 0)}
PYRAMIDS = {(1, 0), (5, 4)}  # Bought another year, and cut the other way.
PADDING = ("#22626c", "#5f2b54", "#2c4a74")
nth = 0
for i, n_ in ((0, 3), (1, 5), (2, 2), (4, 2), (5, 5), (6, 3)):
    a, b_ = plan[i], plan[i + 1]
    total = math.dist(a, b_)
    for k in range(n_):
        w = total / n_ - .34
        hh = 2.5 + .35 * math.sin(k * 2.1 + i)
        x, z, yaw = along(a, b_, total * (k + .5) / n_)
        m, q = frame((x, 1.0, z), (0, yaw, 0))
        nth += 1
        if (i + k) % 2 == 0:
            bf.box((w, hh, .042), q(0, hh / 2, .0265), "stage_black", (0, yaw, 0), bevel=0)
            # The cloth: sewn in channels a hand and a half wide, in three tiers, each half a channel on from the one below, and
            # stuffed; a button where every other pair of seams meets.
            across = max(4, round(w / .21))
            rows = [t_ + f_ for t_ in range(3) for f_ in (0, .15, .85)] + [3]
            deep_ = lambda u, t_: abs(math.sin((u * across + .5 * (t_ % 2)) * math.pi)) ** .55
            tone, dye = {}, rgb(PADDING[(nth * 2 + (i > 3)) % 3])

            def cloth(u, v, w=w, hh=hh, m=m, k=k + i * 7, across=across, tone=tone, rows=rows):
                row = rows[round(v * 9)]
                t_ = min(2, int(row))
                seam = row == int(row)
                x_, y_ = (.5 - u) * (w - .07), .035 + row / 3 * (hh - .07)
                full = 0 if u < 1e-6 or u > 1 - 1e-6 else deep_(u, t_)
                fat = .10 + .06 * full if seam else full
                c = m @ V((x_, y_ - (.012 if not seam and row - t_ > .5 else 0), .050 + fat * (.050 + .010 * noise.noise(V((round(u * across - .5) * 3.1, row * 1.7, k))))))
                tone[tuple(round(q_, 3) for q_ in c)] = .40 + .60 * fat
                return c
            bf.sheet(cloth, across * 4, 9, "baffle", colour=lambda co, tone=tone, dye=dye: tuple(c * tone.get(tuple(round(q_, 3) for q_ in co), .8) for c in dye))
            for t_ in (1, 2):
                for c in range(1, across, 2):
                    u = (c + (0 if t_ == 2 else .5)) / across
                    if .04 < u < .96:
                        bf.lathe([(.017, -.004), (.012, .006), (0, .008)], q((.5 - u) * (w - .07), .035 + t_ / 3 * (hh - .07), .058), "baffle", 5, (90, yaw, 0), caps=False, colour=dye)
            for s in (-1, 1):
                bf.box((.036, hh + .02, .064), q(s * w / 2, hh / 2, .031), "stage_black", (0, yaw, 0), bevel=0)
                bf.box((w + .036, .036, .060), q(0, hh / 2 + s * hh / 2, .0305), "stage_black", (0, yaw, 0), bevel=0)
        else:
            nx, ny = round(w / .6), round(hh / .6)
            tw, th = w / nx, hh / ny
            for c in range(nx):
                # Teal as high as the music goes, one of the other colour on top, and black from there: the meter again, in foam.
                level = 1 + round((ny - 2) * abs(math.sin(nth * 1.37 + c * 1.9)))
                for l in range(ny):
                    x_, y_ = -w / 2 + tw * (c + .5), th * (l + .5)
                    if (i, k, c, l) in gone:
                        for sx, sy in ((-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)):  # What it was stuck with.
                            fm_part.lathe([(.052, 0), (.046, .004), (.018, .007), (0, .005)], q(x_ + sx * .17, y_ + sy * .17, .001), "gaffer", 9, (90, yaw, 0), caps=False, colour=(9, 7.4, 4.6), wobble=.5)
                        continue
                    faded = own.uniform(.82, 1)
                    dye = tuple(v_ * faded for v_ in rgb("#287f7d" if l < level else "#84355f" if l == level else "#46525e"))
                    deep = .052 + own.uniform(-.006, .006)
                    tm = m @ place((x_, y_, 0), (own.uniform(-.5, .5), own.uniform(-.4, .4), own.gauss(0, .5)))
                    if (i, k, c, l) == (5, 2, 1, ny - 1):
                        tm = m @ place((x_, y_, .03), (-7, 0, 2))
                    back = tm.inverted()
                    on = (c + l) % 2
                    x0, y0 = tw / 2 - .002, th / 2 - .002
                    b = bmesh.new()
                    if (i, k) in PYRAMIDS:
                        N_ = 4
                        low = [[b.verts.new(tm @ V((-x0 + 2 * x0 * j / N_, -y0 + 2 * y0 * g / N_, .014))) for g in range(N_ + 1)] for j in range(N_ + 1)]
                        for j in range(N_):
                            for g in range(N_):
                                top = b.verts.new(tm @ V((-x0 + 2 * x0 * (j + .5) / N_, -y0 + 2 * y0 * (g + .5) / N_, deep)))
                                ring = [low[j][g], low[j + 1][g], low[j + 1][g + 1], low[j][g + 1]]
                                for e in range(4):
                                    b.faces.new([ring[e], ring[(e + 1) % 4], top])
                        rim = [low[j][0] for j in range(N_)] + [low[N_][g] for g in range(N_)] + [low[j][N_] for j in range(N_, 0, -1)] + [low[0][g] for g in range(N_, 0, -1)]
                        for e in range(4):
                            side_ = rim[e * N_:(e + 1) * N_] + [rim[(e + 1) * N_ % len(rim)]]
                            under_ = [b.verts.new(tm @ V(((back @ v_.co).x, (back @ v_.co).y, -.004))) for v_ in (side_[-1], side_[0])]
                            b.faces.new(side_[::-1] + under_[::-1])
                        lay = lambda co, back=back, tw=tw, deep=deep: (.5 - (back @ co).x / tw * .8, (2.02 + .46 * max(0, (back @ co).z - .014) / (deep - .014)) / 6)
                        b.normal_update()
                        if b.faces[:][0].normal.dot(tm.to_3x3() @ V((0, 0, 1))) < 0:
                            bmesh.ops.reverse_faces(b, faces=b.faces[:])
                        fm_part._take(b, "foam", Matrix(), smooth=False, uv_all=lay, colour=dye)
                        continue

                    def lay(co, back=back, tw=tw, th=th, on=on):
                        c_ = back @ co
                        u, v = .5 - c_.x / tw, c_.y / th + .5
                        return (v, u) if on else (u, v)
                    # Six wedges, cut with a wire: on the level in one tile, upright in the next.
                    long_, over_ = (y0, x0) if on else (x0, y0)
                    P = lambda a, c_, z_: tuple(tm @ (V((c_, a, z_)) if on else V((a, c_, z_))))
                    teeth = [(-over_ + over_ * 2 * j / 12, deep if j % 2 else .015 + .002 * math.sin(j * 1.9 + k)) for j in range(13)]
                    left, right = ([b.verts.new(P(s * long_, c_, z_)) for c_, z_ in teeth] for s in (-1, 1))
                    feet_ = [[b.verts.new(P(s * long_, e * over_, -.004)) for e in (-1, 1)] for s in (-1, 1)]
                    for j in range(12):
                        b.faces.new([left[j], right[j], right[j + 1], left[j + 1]])
                    b.faces.new([feet_[0][0], *left, feet_[0][1]])
                    b.faces.new([feet_[1][1], *right[::-1], feet_[1][0]])
                    b.faces.new([feet_[0][0], feet_[1][0], right[0], left[0]])
                    b.faces.new([left[-1], right[-1], feet_[1][1], feet_[0][1]])
                    if (i, k, c, l) == (5, 2, 1, ny - 1):  # The only one whose back can be seen.
                        b.faces.new([feet_[0][1], feet_[1][1], feet_[1][0], feet_[0][0]])
                    b.normal_update()
                    if sum(f_.normal.dot(tm.to_3x3() @ V((0, 0, 1))) for f_ in b.faces[:12]) < 0:
                        bmesh.ops.reverse_faces(b, faces=b.faces[:])
                    fm_part._take(b, "foam", Matrix(), smooth=False, uv_all=lay, colour=dye)

# Between the panels the level meter from behind the stage goes on round the hall, tallest by the stage, and up to the door.
tb = r.part("wall_tubes")


def glass(p, at, high, mat):
    """A tube, and the dull ends of it where the works are."""
    x, y, z = at
    p.lathe([(.0185, -high / 2 - .02), (.0185, high / 2 + .02)], at, mat, 10, caps=False)
    for s in (-1, 1):
        p.lathe([(.0180, -.023), (.0212, -.020), (.0212, .022)][::s], (x, y + s * (high / 2 + .02), z), "chrome", 8, (0, 0, 0 if s > 0 else 180), caps=False)


def trough(i, s, high):
    """The tray that a tube lies in, with the spring clips that hold it, and a flex from its foot to the pipe along the wall."""
    a, b_ = plan[i], plan[(i + 1) % len(plan)]
    x, z, yaw = along(a, b_, s)
    m, q = frame((x, 0, z), (0, yaw, 0))
    tb.plate([(-.048, .002), (.048, .002), (.048, .022), (.040, .022), (.022, .010), (-.022, .010), (-.040, .022), (-.048, .022)], high + .07, q(0, 1.035 + high, 0), "edging", (90, yaw, 0))
    for y in (1.0 + high * .16, 1.0 + high * .84):
        for e in (-1, 1):
            tb.box((.003, .016, .034), q(e * .0212, y, .028), "chrome", (0, yaw, 0), bevel=0)


def tube_(i, s, high, k, own=False):
    a, b_ = plan[i], plan[(i + 1) % len(plan)]
    if own:  # The pink ones by the door can be got at, so each of those is a lamp by itself.
        x, z, yaw = along(a, b_, s, .030)
        for y in (.93, 1.07 + high):
            tb.box((.090, .070, .062), (x, y, z), "housing", (0, yaw, 0), bevel=0)
        lamp = r.part("short_tube", (x, 1.0 + high / 2, z), lamp=dict(bulb="neon_pink", light=dict(colour="#ff6fb0", power=1.3, reach=3.6, at=[0, .1, .52], bulb=.2)), loose=True)
        glass(lamp, (0, 0, .012), high, "neon_pink")
        trough(i, s, high)
        return
    x, z, yaw = along(a, b_, s, .030)
    colour = ("neon_teal", "neon_teal", "neon_pink")[k % 3]
    for y in (.93, 1.07 + high):
        tb.box((.090, .070, .062), (x, y, z), "housing", (0, yaw, 0), bevel=0)
    x, z, _ = along(a, b_, s, .042)
    glass(tb, (x, 1.0 + high / 2, z), high, colour)
    trough(i, s, high)
    x, z, _ = along(a, b_, s, .55)
    r.light((x, 1.0 + high * .6, z), "#5ff2e6" if colour == "neon_teal" else "#ff6fb0", 1.1, 3.6, bulb=.2)


k = 0
for i, n_ in ((0, 3), (1, 5), (2, 2), (4, 2), (5, 5), (6, 3)):
    total = math.dist(plan[i], plan[i + 1])
    for j in range(1, n_):
        s = total * j / n_
        near = along(plan[i], plan[i + 1], s)[1] / 14
        tube_(i, s, 1.5 + 2.3 * near + .5 * math.sin(k * 2.3), k)
        k += 1
total = math.dist(plan[7], plan[0])
for off, high, c in ((1.45, 2.5, 0), (2.05, 1.7, 2), (2.65, 1.0, 1)):
    for s in (-1, 1):
        tube_(7, 4.0 + s * off, high, c, c == 2)

# What feeds them: a pipe along the wall from a box of breakers by the door, with a joint under each tube.
cd = r.part("conduits", lm=0)
PIPE, PO = .56, .030
FEET = {}


def foot(i, s):
    FEET.setdefault(i, []).append(s)


for i, n_ in ((0, 3), (1, 5), (2, 2), (4, 2), (5, 5), (6, 3)):
    for j in range(1, n_):
        foot(i, math.dist(plan[i], plan[i + 1]) * j / n_)
total = math.dist(plan[7], plan[0])
for off in (1.45, 2.05, 2.65):
    foot(7, 4.0 - off)
    foot(7, 4.0 + off)
corner = []
for i, c in enumerate(plan):  # the pipe's own corners, a little in from the wall's
    a, d = plan[i - 1], plan[(i + 1) % 8]
    n0, n1 = V(along(a, c, 0, 1)[:2]) - V(a), V(along(c, d, 0, 1)[:2]) - V(c)
    corner.append(V(c) + (n0 + n1) * PO / (1 + n0.dot(n1)))
line = []
for i in [7, 0, 1, 2, 3, 4, 5, 6, 7]:
    a, b_ = plan[i], plan[(i + 1) % 8]
    if not line:
        line.append(V(along(a, b_, 4.0 + 1.45, PO)[:2]))  # The door is in this one, so the pipe begins on one side of it
    elif i == 7:
        line += [corner[7], V(along(a, b_, 4.0 - 1.45, PO)[:2])]  # and stops on the other.
        break
    if i != 7:
        line.append(corner[i])
round_ = []
for a, c, d in zip([None] + line, line, line[1:] + [None]):
    if a is None or d is None:
        round_.append(c)
        continue
    u, v = (a - c).normalized() * .07, (d - c).normalized() * .07
    round_ += [c + u, c + u * .3 + v * .3, c + v]
cd.tube([(q.x, PIPE, q.y) for q in round_], .0105, "duct", seg=6)
for i, at_ in FEET.items():
    a, b_ = plan[i], plan[(i + 1) % 8]
    for s in at_:
        x, z, yaw = along(a, b_, s, .026)
        cd.box((.085, .085, .050), (x, PIPE, z), "duct", (0, yaw, 0), bevel=0)
        x, z, _ = along(a, b_, s, PO)
        cd.tube([(x, PIPE + .040, z), (x, .90, z)], .0085, "duct", seg=6, caps=False)
    total = math.dist(a, b_)
    for k in range(int(total / 1.1)):  # Saddles.
        s = .5 + k * 1.1
        if i == 7 and abs(s - 4.0) < 1.5 or any(abs(s - t) < .08 for t in at_):
            continue
        x, z, yaw = along(a, b_, s, .018)
        cd.box((.018, .052, .034), (x, PIPE, z), "duct", (0, yaw, 0), bevel=0)

# The box of breakers, its door left open, and the thing for putting it out.
sw = r.part("breakers", touch=dict(sounds=["cabinet_0", "cabinet_1"], volume=.35))
m, q = frame((3.30, 1.42, 0), (0, 0, 0))
strip(sw, [[q(sx * w_, sy * h_, z_) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w_, h_, z_ in ((.20, .28, .0), (.20, .28, .11), (.188, .268, .11), (.188, .268, .055))], "duct", smooth=False)
# A plate over the works, with a slot for each row, and only the fronts of them standing out of it.
ROWS = [.165 - l * .160 for l in range(3)]
flat(sw, box_(-.190, -.270, .190, .270), [box_(-.169, y - .0235, .169, y + .0235) for y in ROWS], m, "edging", .078)
for l, y in enumerate(ROWS):
    for k in range(9):
        off_ = (l, k) == (1, 6)
        sw.box((.0355, .0455, .030), q(-.148 + k * .037, y, .070), "tape_white", bevel=0)
        sw.box((.013, .021, .013), q(-.148 + k * .037, y + (-.006 if off_ else .006), .089), "tie" if off_ else "rubber", (24 if off_ else -24, 0, 0), bevel=0)
for x in (-.165, .165):
    for y in (-.250, .250):
        bolt(sw, q(x, y, .078), (90, 0, 0), .8)
# Its door, folded at the edges, swung back almost to the wall.
dm = m @ place((.204, 0, .110), (0, 154, 0))
sw.box((.396, .556, .003), tuple(dm @ V((-.202, 0, .0045))), "duct", turn(sw, dm), bevel=0)
for a, b_, w_, h_ in ((-.202, .2765, .396, .003), (-.202, -.2765, .396, .003), (-.0055, 0, .003, .556), (-.3985, 0, .003, .556)):
    sw.box((w_, h_, .016), tuple(dm @ V((a, b_, -.005))), "duct", turn(sw, dm), bevel=0)
sw.lathe([(.013, 0), (.013, .004), (.008, .006), (.008, .016), (0, .017)], tuple(dm @ V((-.372, 0, .006))), "chrome", 10, turn(sw, dm, (90, 0, 0)), caps=False)
for y in (-.200, .200):
    sw.lathe([(.0065, -.022), (.0065, .022)], q(.204, y, .112), "chrome", 8)
for x in (3.18, 3.30, 3.42):
    sw.tube([(x, 1.14, .050), (x, PIPE + .14, .050), (x - .01, PIPE + .05, .034), (x - .06, PIPE, .031)], .0105, "duct", seg=7, caps=False)
sw.box((.40, .09, .05), (3.28, PIPE, .027), "duct", bevel=.005)
EX = (3.74, .30, .115)
r.mat("bottle_red", "#8e2026", gloss=.6)
sw.lathe([(.040, .0), (.066, .004), (.070, .020), (.070, .400), (.060, .438), (.034, .462), (.020, .468), (.020, .490)], EX, "bottle_red", 28)
sw.lathe([(.0700, .149), (.0726, .151), (.0726, .299), (.0700, .301)], EX, "tape_white", 28, caps=False)
sw.lathe([(.026, .486), (.026, .520), (.012, .526)], EX, "chrome", 12, caps=False)
sw.box((.022, .010, .150), (EX[0], .838, EX[2] + .050), "rubber", (14, 0, 0), bevel=.003)
sw.box((.018, .009, .130), (EX[0], .812, EX[2] + .048), "rubber", (30, 0, 0), bevel=.003)
sw.curve([(EX[0] - .02, .806, EX[2]), (EX[0] - .085, .790, EX[2] + .01), (EX[0] - .098, .62, EX[2] + .02), (EX[0] - .088, .47, EX[2] + .025)], .0095, "rubber", seg=7, steps=3)
sw.lathe([(.010, 0), (.026, -.12), (.0255, -.122), (.009, -.01)], (EX[0] - .087, .475, EX[2] + .025), "rubber", 12, caps=False)
sw.box((.05, .30, .046), (EX[0], .56, .024), "bottle_red", bevel=0)
for y in (.46, .64):
    sw.lathe([(.0725, y - .3 - .008), (.0735, y - .3), (.0725, y - .3 + .008)], EX, "chrome", 20, caps=False)

# Bills, one over another, up with whatever tape there was, on the wall that people see as they leave.
PAPER = [(4, 4), (312, 4), (620, 4), (4, 436), (312, 436), (620, 436)]
bl = r.part("bills", lm=0)
own = random.Random(724)


def bill(p, which, m, w=.42, lift=(0, 0, 0, 0), tape="gaffer", n=(5, 7), corners=(0, 1, 2, 3)):
    """A sheet of paper hung on z = 0 of m. lift: how far each corner has come away, from the foot at the reader's left."""
    px, py = PAPER[which]
    hh = w * 424 / 300

    def skin(u, v):
        c = [(1 - u) * (1 - v), u * (1 - v), (1 - u) * v, u * v]
        z_ = .004 + .0025 * math.sin(u * 7 + which) * math.sin(v * 5 + which * 2) + sum(l * max(0, k - .55) ** 2 / .2 for l, k in zip(lift, c))
        return m @ V(((.5 - u) * w, (v - .5) * hh, z_))
    p.sheet(skin, *n, "gig_paper", uv_at=((px + 2) / 1024, 1 - (py + 422) / 1024), uv_scale=(296 / 1024, 420 / 1024))
    for k in corners:
        if lift[k]:
            continue
        sx, sy = (1 if k % 2 == 0 else -1), (-1 if k < 2 else 1)
        a = own.uniform(30, 60) * sx * sy
        at = m @ V((sx * (w / 2 - .012), sy * (hh / 2 - .012), .0095))
        p.box((.085, .024, .0012), tuple(at), tape, turn(p, m, (0, 0, a)), bevel=0)


for which, x, y, w, roll, lift, tape in ((3, -3.42, 2.34, .42, 1.6, (0, 0, 0, .05), "gaffer"), (0, -3.10, 1.70, .42, -2.2, (.04, 0, 0, 0), "tape_white"), (2, -3.62, 1.62, .42, 3.0, (0, 0, 0, 0), "gaffer"),
                                         (1, -3.36, 1.12, .36, -1.0, (0, .05, 0, 0), "tape_teal"), (0, 3.42, 2.42, .42, 2.4, (0, .06, 0, 0), "gaffer"), (1, 3.02, 2.30, .42, -1.8, (0, 0, 0, 0), "tape_white"),
                                         (2, -1.75, 3.86, .52, -2.0, (0, 0, .05, 0), "gaffer"), (3, 1.72, 3.92, .52, 2.6, (0, 0, 0, 0), "gaffer")):
    bill(bl, which, place((x, y, .003 + .009 * (which % 3)), (0, 0, roll)), w, lift, tape)
    if not any(lift):   # only what lies flat can have another laid on it
        title = ("Thirty-nine", "Leek and levels", "Two ribbons", "A record")[which]
        r.spot("art", (x, y, .0085 + .009 * (which % 3)), (0, 0, roll), name="bill " + ("thirty nine", "leek", "ribbons", "record")[which], size=[w, round(w * 424 / 300, 4)], framed=False, title=title)
for x, y, a in ((-2.92, 2.40, 20), (-3.82, 2.02, 60), (-2.94, 1.28, -30), (3.72, 1.98, 40), (2.78, 1.92, -14), (-3.02, 2.66, 75)):  # Where others were.
    bl.box((own.uniform(.05, .09), .024, .0016), (x, y, .0012), ("gaffer", "tape_white")[own.random() < .5], (0, 0, a), bevel=0)
    bl.box((own.uniform(.025, .05), own.uniform(.02, .04), .0014), (x + .012, y - .012, .0030), "tape_white", (0, 0, a + 20), bevel=0)

# The roof: iron from wall to wall, and the pipe that lets the crowd breathe.
rf = r.part("roof_iron", lm=.5)


def between(z):
    """Where the walls are, at that depth."""
    xs = sorted(a[0] + (b_[0] - a[0]) * (z - a[1]) / (b_[1] - a[1]) for a, b_ in zip(plan, plan[1:] + plan[:1]) if min(a[1], b_[1]) <= z < max(a[1], b_[1]))
    return xs[0], xs[-1]


for z in (1.4, 2.86, 4.37, 5.80, 7.25, 8.84, 10.32, 11.80, 13.22):
    x0, x1 = between(z)
    x0, x1 = x0 - .05, x1 + .05
    rf.sweep([(-.045, -.170), (.045, -.170), (.045, -.158), (.006, -.150), (.006, .02), (-.006, .02), (-.006, -.150), (-.045, -.158)], [(x0 + (x1 - x0) * k / 5, h(x0 + (x1 - x0) * k / 5, z), z) for k in range(6)], "stage_black", smooth_path=True)
DX, DY = -6.42, 6.18
prof = [(.0, 0), (.236, .0), (.240, .02)]
for k in range(1, 9):
    prof += [(.240, k * .74 - .025), (.262 if k % 2 else .247, k * .74), (.240, k * .74 + .025)]
prof += [(.240, 6.8), (.18, 6.86), (0, 6.87)]
rf.lathe(prof, (DX, DY, 3.75), "duct", 14, (90, -1.2, 0), caps=False)
for z in (4.6, 6.5, 8.4, 10.0):  # Straps to the roof.
    x = DX - (z - 3.75) * math.tan(math.radians(1.2))
    up_ = h(x, z)
    ring = [(x + .241 * math.cos(a), DY + .241 * math.sin(a), z) for a in [math.radians(180 + 180 * j / 12) for j in range(13)]]
    line = [(x - .241, up_, z)] + ring + [(x + .241, up_, z)]
    strip(rf, [[(q[0] + (q[0] - x) * e * .02, q[1] + (min(q[1], DY) - DY) * e * .02, q[2] + d) for d, e in ((-.018, 0), (.018, 0), (.018, 1), (-.018, 1))] for q in line], "duct")
for z in (5.5, 7.4, 9.3):  # And the mouths, each with its louvres.
    x = DX - (z - 3.75) * math.tan(math.radians(1.2))
    m = place((x, DY, z), (28, 90, 0))
    strip(rf, [[tuple(m @ V((sx * w_, sy * h_, z_))) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w_, h_, z_ in ((.29, .10, .19), (.29, .10, .262), (.27, .082, .262), (.27, .082, .235))], "duct", smooth=False)
    rf.box((.54, .164, .006), tuple(m @ V((0, 0, .234))), "rubber", turn(rf, m), bevel=0)
    for e in (-.055, -.018, .018, .055):
        rf.box((.54, .028, .004), tuple(m @ V((0, e, .250))), "duct", turn(rf, m, (38, 0, 0)), bevel=0)

# The stage: a deck with a lip, a cloth-covered front set back under it, and light tucked beneath the lip.
def front(d=0.0, n=42):
    """The curve of the front, drawn in by d, from the right to the left."""
    out = []
    for k in range(n + 1):
        a = math.pi * k / n
        nx, nz = math.cos(a) / 5.2, -math.sin(a) / 2.8
        s = d / math.hypot(nx, nz)
        out.append((math.cos(a) * 5.2 - nx * s, SZ + 1.4 - math.sin(a) * 2.8 - nz * s))
    return out


BACK = 13.18
st = r.part("stage", solid=True)
st.prism(front() + [(-5.2, BACK), (5.2, BACK)], .055, (0, SH - .055, 0), "stage_ply", bevel=.012)
st.prism(front(.115) + [(-5.13, BACK - .02), (5.13, BACK - .02)], SH - .055, (0, 0, 0), "stage_side")
# The cloth hangs in pleats, and has been kicked at the hem.
def pleats(y, kick):
    out = []
    for k, (x, z) in enumerate(front(.092, 330)):
        n_ = V((x / 27.04, (z - SZ - 1.4) / 7.84)).normalized() * (.013 * math.sin(k * 1.62) + kick * .018 * noise.noise(V((k * .09, 1, 0))))
        out.append((x + n_.x, y, z + n_.y))
    return out


strip(st, [pleats(.008, 1), pleats(.30, .4), pleats(SH - .056, 0)], "stage_side", closed=False)
st.tube([(x, SH - .055 - .020, z) for x, z in front(.026)], .021, "neon_teal", seg=7)
st.tube([(x, SH * .42, z) for x, z in front(.058)], .013, "neon_pink", seg=6)
for k in range(1, 24):
    (x, z), (x1, z1) = front(.062, 24)[k], front(.062, 24)[k - 1]
    yaw = math.degrees(math.atan2(x / 27.04, (z - SZ - 1.4) / 7.84))
    st.box((.035, SH - .06, .012), (x, (SH - .06) / 2, z), "stage_black", (0, yaw, 0), bevel=0)
    st.box((.022, .036, .016), (front(.052, 24)[k][0], SH * .42, front(.052, 24)[k][1]), "truss", (0, yaw, 0), bevel=0)
# Steps, up to the left of it as you come in, with a rail on the open side.
SX, SYAW = -3.6, -152.7
m, q = frame((SX, 0, 8.68), (0, SYAW, 0))
RISE, GO = SH / 5, .29
for k in range(1, 5):
    z1 = (5 - k) * GO + .02
    z0 = z1 - GO if k < 4 else -.10
    y = RISE * k
    st.box((1.40, .036, z1 - z0 + .02), q(0, y - .018, (z0 + z1) / 2), "stage_black", (0, SYAW, 0), bevel=.007)
    st.box((1.38, RISE - .036, .018), q(0, y - RISE / 2 - .018, z1 - .022), "stage_side", (0, SYAW, 0), bevel=0)
    st.box((1.30, .012, .008), q(0, y - .046, z1 - .010), "neon_teal", (0, SYAW, 0), bevel=0)
    st.box((1.34, .003, .030), q(0, y + .0010, z1 - .020), "truss", (0, SYAW, 0), bevel=0)
for s in (-1, 1):
    side_ = [(-.10, 0), (4 * GO + .012, 0)]
    for k in range(1, 5):
        z1 = (5 - k) * GO + .012
        side_ += [(z1, RISE * k - .034), (z1 - GO if k < 4 else -.10, RISE * k - .034)]
    st.plate(side_, .024, q(s * .700 + .012, 0, 0), "stage_black", (0, SYAW - 90, 0))
for x_ in (.655,):
    low, high = q(x_, RISE, 4 * GO - .13), q(x_, RISE * 4, .10)
    a_, b_ = V(low) + V((0, .92, 0)), V(high) + V((0, .92, 0))
    d_ = (V(q(0, 0, 1)) - V(q(0, 0, 0)))
    st.tube([low, a_], .019, "truss", seg=10)
    st.tube([high, b_], .019, "truss", seg=10)
    along_ = (a_ - b_).normalized()
    turned_ = lambda p0, p1, p2: [p0 * (1 - t) ** 2 + p1 * 2 * t * (1 - t) + p2 * t * t for t in [i / 5 for i in range(6)]]
    low_, high_ = a_ + along_ * .17, b_ - along_ * .13
    st.tube(turned_(low_ + V((0, -.24, 0)), low_ + V((0, -.09, 0)), a_ + along_ * .06) + turned_(b_ - along_ * .03, high_, high_ + V((0, -.12, 0))), .021, "truss", seg=10, ends="round")
    for e in (low, high):
        st.lathe([(.045, 0), (.045, .006), (.024, .012)], e, "truss", 16)
        for k in range(3):
            bolt(st, (e[0] + .034 * math.sin(k * 2.1), e[1] + .005, e[2] + .034 * math.cos(k * 2.1)), (0, 0, 0), .7)
# Every tile answers a foot.
n = 0
for i in range(-4, 5):
    for j in range(5):
        x, z = i * .93, 8.55 + j * .93
        if z - .45 < SZ + 1.4 - 2.8 * math.sqrt(max(0, 1 - (min(5.1, abs(x) + .45) / 5.2) ** 2)) + .12:
            continue
        pink = (i + j) % 2 == 0
        t = r.part("tile", (x, SH + .012, z), flash=dict(colour="#ff5fae" if pink else "#6ffff0", power=1.0, fade=1.1, sounds=[f"key_{(i + 4 + j * 2) % 6}"], volume=.28, tags=["Foot", "Hand", "Finger"], size=[.86, .3, .86], cooldown=.25), loose=True, lm=0)
        strip(t, [[(sx * w_, y, sz * w_) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w_, y in ((.43, -.014), (.43, .008), (.424, .014))], "tile_pink" if pink else "tile_glass", caps=True, uv_all=lambda co, s=1 - 2 * (n % 2): (co.x * s / .86 + .5, co.z * s / .86 + .5))
        n += 1
print("tiles", n)

# Thirty-nine. San kyuu. Two letters bent out of sheet, with lit faces, stood off the wall on rails.
arc = lambda cx, cy, rad, a0, a1, n: [(cx + rad * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + rad * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
bez = lambda a, b, c, n: [((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * b[0] + t * t * c[0], (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * b[1] + t * t * c[1]) for t in [i / n for i in range(n + 1)]]
DIGITS = [
    [arc(-1.25, 5.06, .61, 152, -90, 28) + [(-1.52, 4.45)], [(-1.52, 4.45)] + arc(-1.25, 3.695, .755, 90, -152, 32)],
    [arc(1.20, 4.93, .74, 0, 360, 48), bez((1.94, 4.93), (1.98, 3.86), (1.02, 2.98), 14)],
]


def letter(p, strokes, half, z0, deep, face, edge, back=True, rim=0):
    """A flat shape that follows strokes, half to either side, facing the hall, with sides going back. rim: how far the
    sides stand out in front of the face, as they do on a sign with its glass in a tray. It gives the lines round the shape."""
    spots, seams = [], []
    far = lambda q, line: min((V(q) - (V(a) + (V(b) - V(a)) * max(0, min(1, (V(q) - V(a)).dot(V(b) - V(a)) / (V(b) - V(a)).length_squared)))).length for a, b in zip(line, line[1:]))
    for line in strokes:
        ring = math.dist(line[0], line[-1]) < 1e-6
        rails = ([], [])
        for i, c_ in enumerate(line):
            a = line[i - 1] if i else (line[-2] if ring else line[0])
            b = line[i + 1] if i < len(line) - 1 else (line[1] if ring else line[-1])
            d = (V(b) - V(a)).normalized()
            for s, rail in ((1, rails[0]), (-1, rails[1])):
                rail.append((c_[0] - d.y * half * s, c_[1] + d.x * half * s))
        for loop in ((rails[0][:-1], rails[1][:-1]) if ring else (rails[0] + rails[1][::-1],)):
            base = len(spots)
            spots += loop
            seams += [(base + i, base + (i + 1) % len(loop)) for i in range(len(loop))]
    out, _, tris, *_ = delaunay_2d_cdt([V(q) for q in spots], seams, [], 0, 1e-5)
    keep = []
    for tri in tris:
        c_ = sum((out[i] for i in tri), V((0, 0))) / 3
        for line in strokes:
            a, b = V(line[-2]), V(line[-1])
            a1, b1 = V(line[1]), V(line[0])
            past = math.dist(line[0], line[-1]) > 1e-6 and any((c_ - e).dot(e - i_) > 1e-6 and (c_ - e).length < half * 1.5 for e, i_ in ((b, a), (b1, a1)))
            if far(c_, line) < half and not past:
                keep.append(tri)
                break
    b = bmesh.new()
    vs = {}
    for tri in keep:
        for i in tri:
            vs.setdefault(i, b.verts.new((out[i].x, out[i].y, z0)) if i not in vs else vs[i])
        face_ = b.faces.new([vs[i] for i in tri])
        face_.normal_update()
        if face_.normal.z > 0:
            face_.normal_flip()
    edges_ = [(e.verts[0].co.copy(), e.verts[1].co.copy(), e.link_faces[0].calc_center_median()) for e in b.edges if e.is_boundary]
    p._take(b, face, Matrix(), smooth=False)
    key = lambda v: (round(v.x, 5), round(v.y, 5))
    out_, runs_, at_ = {}, {}, {}
    for a, c_, mid in edges_:
        n_ = V((-(c_ - a).y, (c_ - a).x, 0)).normalized()
        if n_.dot((a + c_) / 2 - mid) < 0:
            n_, a, c_ = -n_, c_, a
        runs_[key(a)] = key(c_)
        for v in (a, c_):
            out_[key(v)] = out_.get(key(v), V((0, 0, 0))) + n_
            at_[key(v)] = v
    loops = []
    while runs_:
        k, loop = next(iter(runs_)), []
        while k in runs_:
            loop.append(k)
            k = runs_.pop(k)
        loops.append([(at_[k], out_[k].normalized()) for k in loop])
    for loop in loops:
        rows = [(0, deep), (0, -rim)] + ([(-.007, -rim), (-.007, 0)] if rim else [])
        b = bmesh.new()
        vs = [[b.verts.new(v + n_ * d + V((0, 0, z_))) for v, n_ in loop] for d, z_ in rows]
        for lo, hi in zip(vs, vs[1:]):
            for i in range(len(loop)):
                j = (i + 1) % len(loop)
                b.faces.new([lo[i], lo[j], hi[j], hi[i]])
        b.normal_update()
        way = sum(f_.normal.dot(loop[i][1]) for i, f_ in enumerate(b.faces[:len(loop)]))
        if way < 0:
            bmesh.ops.reverse_faces(b, faces=b.faces[:])
        p._take(b, edge, Matrix())
    loops = [[v for v, _ in loop] for loop in loops]
    if not back:
        return loops
    b = bmesh.new()
    vs = {}
    for tri in keep:
        for i in tri:
            if i not in vs:
                vs[i] = b.verts.new((out[i].x, out[i].y, z0 + deep))
        face_ = b.faces.new([vs[i] for i in tri])
        face_.normal_update()
        if face_.normal.z < 0:
            face_.normal_flip()
    p._take(b, edge, Matrix(), smooth=False)
    return loops


def longer(line, d):
    """A line drawn on a little at any end that is really an end."""
    if math.dist(line[0], line[-1]) < 1e-6:
        return line
    a, b = V(line[0]), V(line[-1])
    return [tuple(a + (a - V(line[1])).normalized() * d)] + line[1:-1] + [tuple(b + (b - V(line[-2])).normalized() * d)]


bk = r.part("backdrop", smooth_angle=35)
for strokes in DIGITS:
    letter(bk, strokes, .262, 13.758, .07, "sign_face", "housing", back=False, rim=.048)
    # The glass itself, bent to go round inside, on little posts, with the black ends where the leads go in.
    ghost = r.part("ghost")
    lines = letter(ghost, strokes, .150, 0, .01, "sign_face", "housing", back=False)
    r.parts.remove(ghost)
    r._names.discard("ghost")
    for line in lines:
        ring, run = [line[0]], 0
        for a, c in zip(line, line[1:]):
            if (c - ring[-1]).length > .080:
                ring.append(c)
        ring = [V((q.x, q.y, 13.728)) for q in ring if (q - line[0]).length > .03 or q is line[0]]
        low = min(range(len(ring)), key=lambda i: ring[i].y)
        ring = ring[low + 1:] + ring[:low]
        bk.tube(ring, .0165, "sign_tube", seg=7, caps=False, _smooth=True)
        for q, d in ((ring[0], ring[0] - ring[1]), (ring[-1], ring[-1] - ring[-2])):
            bk.tube([q - d.normalized() * .045, q + d.normalized() * .012, q + d.normalized() * .018 + V((0, 0, .032))], .0185, "housing", seg=8)
        for q in ring[4:-3:9]:
            bk.lathe([(.006, 0), (.006, .020)], (q.x, q.y, 13.757), "chrome", 6, (-90, 0, 0), caps=False)
    letter(bk, [longer(line, .05) for line in strokes], .312, 13.812, .035, "neon_pink", "neon_pink")
wall_z = lambda x: 14.1 + (x + 4.4) * .3 / 8.4
for y in (3.05, 4.45, 5.60):
    bk.box((5.1, .045, .045), (0, y, 13.866), "truss", bevel=.004)
    for x in (-2.35, 0, 2.35):
        d = wall_z(x) - 13.885
        bk.box((.04, .04, d + .03), (x, y, 13.885 + d / 2), "truss", bevel=0)
        bk.box((.13, .13, .012), (x, y, wall_z(x) - .008), "truss", (0, -2.05, 0), bevel=0)
rope(bk, [(-.1, 3.05, 13.89), (-.1, 2.2, 13.98), (-.12, 1.0, 14.10), (-.4, .03, 14.12)], .008)

# The level meter comes up out of a slot along the back of the stage.
for z, d in ((BACK + .035, .03), (BACK + .335, .03)):
    st.box((9.6, SH + .27, d), (0, (SH + .27) / 2, z), "stage_black", bevel=0)
for z, d in ((BACK + .062, .105), (BACK + .295, .130)):
    st.box((9.72, .022, d), (0, SH + .270, z), "stage_black", bevel=.004)
for s in (-1, 1):
    st.box((.03, SH + .27, .33), (s * 4.816, (SH + .27) / 2, BACK + .185), "stage_black", bevel=0)
st.box((9.6, .02, .30), (0, .01, BACK + .185), "rubber", bevel=0)
for i in range(31):
    x = -4.6 + i * .307
    hh = .35 + 1.5 * abs(math.sin(i * .9) * math.cos(i * .37)) + .4 * math.exp(-(x / 2) ** 2)
    b = r.part("level_bar", (x, SH + .02, BACK + .172), idle=dict(bob=[0, .22 * (hh - .3), 0], period=.92 + .11 * (i % 5), offset=(i * .37) % 1), lm=0, loose=True)
    st.tube([(x, .018, BACK + .172), (x, .96, BACK + .172)], .011, "truss", seg=4, caps=False)  # It rides up and down on this.
    b.box((.2, hh + .2, .06), (0, hh / 2 - .4, 0), "meter_teal" if i % 4 else "meter_pink", bevel=.012, uv_all=lambda co, top=hh - .3: (co.x / .2 + .5, (co.y - top) / .1))

# Two ribbons, tied up high, falling either side of an empty place.
rb = r.part("ribbons", smooth_angle=70)
for s in (-1, 1):
    top = V((s * 2.1, 6.25, 11.4))
    path = lambda v, s=s: V((s * (2.1 + 1.75 * math.sin(v * 1.9) + .55 * math.sin(v * 5.2)), 6.25 + .5 * math.sin(v * 3.1) - 5.2 * v ** 1.25, 11.4 + .7 * math.sin(v * 4) - .5 * v))
    # Each is a bundle of satin locks: gathered in the knot, full below it, and every lock with a point and a curl of its own.
    locks, own = 17, random.Random(39 + s)
    for k in range(locks):
        inner = k >= 12  # these fill the middle, so that nobody sees through it
        ang = 2 * math.pi * (k / 12 if not inner else (k - 12) / 5 + .1)
        far, long_ = (.42 if inner else 1), own.uniform(.80, 1) if k % 3 else own.uniform(.93, 1.03)
        curl, sway, wide = own.uniform(.10, .26) * own.choice((-1, 1)), own.uniform(0, 6.28), own.uniform(.85, 1.2)
        tone = {}

        def lock(u, v, ang=ang, far=far, long_=long_, curl=curl, sway=sway, wide=wide, tone=tone, s=s):
            t = v * long_
            c, along_ = path(t), (path(t + .01) - path(max(0, t - .01))).normalized()
            right = along_.cross(V((0, 0, 1))).normalized()
            out = right.cross(along_).normalized()
            full = .055 + .30 * math.sin(math.pi * min(1, t * .80 + .015)) ** .85
            a_ = ang + 1.0 * t * s + .22 * math.sin(t * 6 + sway)
            way = right * math.cos(a_) + out * (math.sin(a_) * .62)
            side = (right * -math.sin(a_) + out * (math.cos(a_) * .62)).normalized()
            tip = max(0, (v - .72) / .28)
            w = (.075 + .175 * math.sin(math.pi * min(1, v * .72 + .04))) * wide * min(1, (1 - v) / .42 + .012) ** .72
            e = 2 * u - 1
            p = c + way * full * far + side * (e * w / 2) + way.normalized() * ((1 - e * e) * w * .34) + side * (curl * tip ** 2) + way * (abs(curl) * .5 * tip ** 3)
            # Satin: a bright line down the round of it, dark where it goes under the next, and a sheen that comes and goes.
            tone[tuple(round(q_, 3) for q_ in p)] = (.40 + .60 * (1 - e * e) ** .8) * (.86 + .14 * math.sin(t * 9 + sway)) * (.62 if inner else 1) * (.72 + .28 * min(1, v / .10))
            return p
        rb.sheet(lock, 4, 18, "ribbon_teal", uv_scale=(1, 1), colour=lambda co, tone=tone: (tone.get(tuple(round(q_, 3) for q_ in co), .8),) * 3)
    # The knot: a band wound twice round, a bow, and a ring to hang it by.
    lean_ = (10 * s, 22, 12 * s)
    m, q = frame(top, lean_)
    for y, rad in ((-.055, .125), (.030, .132)):
        rb.lathe([(rad - .03, y - .045), (rad + .006, y - .020), (rad + .006, y + .020), (rad - .03, y + .045)], tuple(top), "tie", 16, lean_, caps=False)
    rb.lathe([(0, -.115), (.060, -.112), (.100, -.10), (.112, .02), (.095, .085), (.030, .115), (0, .118)], tuple(top), "ribbon_teal", 14, lean_, caps=False)
    for e in (-1, 1):
        def loop_(u, v, e=e):
            a = u * 2 * math.pi
            swell = math.sin(math.pi * min(1, .12 + .88 * (.5 - .5 * math.cos(a))))
            far_ = .5 - .5 * math.cos(a)
            return m @ V((e * (.02 + .37 * far_), (v - .5) * (.07 + .17 * far_) + .07 * far_ - .05 * far_ ** 3, .135 + .085 * math.sin(a) * swell - .03 * far_))
        rb.sheet(loop_, 14, 2, "tie", both=True)
        rb.sheet(lambda u, v, e=e: m @ V((e * (.02 + .20 * v + (u - .5) * (.06 + .07 * v)), -.03 - .34 * v + .10 * (u - .5) * v * e, .145 + .02 * math.sin(v * 5))), 2, 7, "tie", both=True)
    pad_ = m @ V((0, .0, .135))
    rb.ball(.052, tuple(pad_), "tie", (1.0, 1.1, .7), 9, lean_)
    eye = m @ V((0, .118, 0))
    up = V((eye.x, h(eye.x, eye.z), eye.z))
    rb.tube([eye + V((.024 * math.cos(a), .024 + .024 * math.sin(a) - .006, 0)) for a in [j / 12 * 2 * math.pi for j in range(13)]], .005, "chrome", seg=6, caps=False)
    rb.tube([eye + V((0, .042, 0)), up + V((0, -.05, 0))], .004, "chrome", seg=6)
    rb.lathe([(.010, 0), (.012, .004), (.012, .040), (.008, .045)], tuple(eye + V((0, .05, 0))), "chrome", 8)
    rb.lathe([(.008, -.055), (.016, -.050), (.016, -.030), (.055, -.018), (.060, .004)], tuple(up), "truss", 18)

# The microphone. It is on. Its grille is towards whoever sings.
mic = r.part("mic", (0, SH + .03, 10.0), solid=True)
G = -.004  # The top of the tiles, from here.
mic.lathe([(.140, G), (.146, G + .004), (.146, G + .012), (.138, G + .019), (.040, G + .026), (.021, G + .034), (.021, G + .058), (.0125, G + .064)], (0, 0, 0), "housing", 36, caps=False)
mic.lathe([(.0115, .05), (.0115, .84)], (0, 0, 0), "chrome", 16, caps=False)
mic.lathe([(.0115, .800), (.0165, .806), (.0165, .815), (.0185, .820), (.0185, .866), (.0165, .871), (.0165, .880), (.0085, .886)], (0, 0, 0), "rubber", 14, caps=False)
mic.lathe([(.0080, .86), (.0080, 1.300), (.0110, 1.302), (.0110, 1.316), (.0065, 1.318), (.0065, 1.332), (0, 1.333)], (0, 0, 0), "chrome", 16, caps=False)
TILT = 24
for s in (-1, 1):
    mic.box((.006, .034, .020), (s * .0105, 1.334, 0), "rubber", bevel=.002, segments=2)
mic.lathe([(.0045, -.0175), (.0045, .0175)], (0, 1.340, 0), "chrome", 10, (0, 0, 90))
mh = r.part("mic_head", (0, SH + 1.41, 10.02), grab=dict(name="Microphone", mass=.3, sounds=["metal_1"], home_after=25), touch=dict(sounds=["key_4", "key_5"], volume=.4, burst="notes", count=5))
# Lying in its clip, along a line tilted up at the singer.
ax = V((0, math.sin(math.radians(TILT)), math.cos(math.radians(TILT))))
nx = V((0, math.cos(math.radians(TILT)), -math.sin(math.radians(TILT))))
O = V((0, -.010, -.010))  # The middle of the clip, from the head's own pivot.
mr = (90 - TILT, 0, 0)
mh.lathe([(.0066, -.1155), (.0078, -.118), (.0096, -.118), (.0108, -.116), (.0108, -.101), (.0101, -.0995), (.0101, -.0980), (.0120, -.0965), (.0127, -.060), (.0150, .020), (.0168, .050), (.0190, .064), (.0190, .070)], tuple(O), "housing", 22, mr, caps=False)
mh.lathe([(0, -.1120), (.0068, -.1120), (.0068, -.1160)], tuple(O), "rubber", 14, mr, caps=False)
for k in range(3):
    a = 2 * math.pi * k / 3 + .5
    mh.lathe([(0, -.1172), (.0009, -.1168), (.0009, -.1118)], tuple(place(tuple(O), mr) @ V((.0036 * math.cos(a), 0, .0036 * math.sin(a)))), "chrome", 6, mr, caps=False)
mh.lathe([(.0193, .066), (.0208, .068), (.0208, .0735), (.0193, .0755)], tuple(O), "neon_teal", 22, mr, caps=False)
# The basket: woven wire, a pressed band where its halves meet, and a collar that it screws into.
mh.lathe([(.0190, .0745), (.0216, .0760), (.0222, .0790), (.0222, .0815)], tuple(O), "chrome", 22, mr, caps=False)
mh.lathe([(.0220, .0810), (.0240, .0870), (.0254, .0935)], tuple(O), "grille", 22, mr, caps=False)
mh.lathe([(.0254, .0932), (.0268, .0942), (.0270, .0968), (.0268, .0994), (.0254, .1004)], tuple(O), "chrome", 22, mr, caps=False)
mh.lathe([(.0254, .1002), (.0251, .1070), (.0238, .1140), (.0214, .1210), (.0177, .1268), (.0126, .1312), (.0066, .1338), (0, .1346)], tuple(O), "grille", 22, mr, caps=False)
# Its switch in a slot, and a turn of tape with somebody's mark, so that it finds its way back to them.
mh.box((.0084, .0250, .0018), tuple(O + ax * .010 + nx * .0148), "rubber", (-TILT, 0, 0), bevel=.0006)
mh.box((.0056, .0085, .0046), tuple(O + ax * .014 + nx * .0158), "chrome", (-TILT, 0, 0), bevel=.0012)
mh.lathe([(.01262, -.072), (.0133, -.0718), (.0136, -.0575), (.01285, -.0573)], tuple(O), "tape_pink", 22, mr, caps=False)
clipat = V((0, 1.38, .02)) + O
for lo_, hi_, inside in ((.0172, .0172, False), (.0147, .0147, True)):
    rings = []
    for y in (-.030, .022):
        k = (y + .118) / .19 * .001
        rings.append([tuple(clipat + ax * y + V((math.sin(a) * (lo_ + k), 0, 0)) - nx * math.cos(a) * (lo_ + k)) for a in [math.radians(-125 + 250 * i / 16) for i in range(17)]])
    strip(mic, rings, "rubber", closed=False, inside=inside)
for y in (-.030, .022):
    k = (y + .118) / .19 * .001
    A_ = [clipat + ax * y + V((math.sin(a), 0, 0)) * (rad + k) - nx * math.cos(a) * (rad + k) for rad in (.0147, .0172) for a in [math.radians(-125 + 250 * i / 16) for i in range(17)]]
    mic.sheet(lambda u, v, A_=A_: A_[round(v) * 17 + round(u * 16)], 16, 1, "rubber", both=True)
for s in (-1, 1):
    a = math.radians(125 * s)
    e0, e1 = ([clipat + ax * y + V((math.sin(a), 0, 0)) * rad - nx * math.cos(a) * rad for y in (-.030, .022)] for rad in (.0152, .0177))
    mic.sheet(lambda u, v, e0=e0, e1=e1: (e0 if v < .5 else e1)[round(u)], 1, 1, "rubber", both=True)
mic.tube([(0, 1.340, 0), tuple(clipat - nx * .0165)], .0078, "rubber", seg=12)

# Two box trusses, slung from the roof. Four chords, laced on every side, bolted end to end.
tr = r.part("truss")
TY, HALF, CH = 6.85, .145, .0245
trz = {}
for z, w, count in ((8.6, 6.2, 5), (12.6, 5.6, 4)):
    corners = [(TY + a * HALF, z + b * HALF) for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
    for y, zz in corners:
        tr.tube([(-w, y, zz), (w, y, zz)], CH, "truss", seg=7)
    step = 2 * w / count
    for k in range(count + 1):
        x = -w + k * step
        for off in ((.05,) if k == 0 else (-.05,) if k == count else (-.075, .075)):
            for (y0, z0), (y1, z1) in zip(corners, corners[1:] + corners[:1]):
                tr.tube([(x + off, y0, z0), (x + off, y1, z1)], .0125, "truss", seg=4, caps=False)
        for y, zz in corners:
            if k in (0, count):
                s = -1 if k == 0 else 1
                tr.lathe([(.0245, -.002), (.0290, .000), (.0290, .012), (0, .013)], (x, y, zz), "truss", 10, (0, 0, -90 * s), caps=False)
            else:
                tr.lathe([(CH, -.052), (.0300, -.046), (.0300, .046), (CH, .052)], (x, y, zz), "truss", 6, (0, 0, -90), caps=False)
    bays = 3 if z < 10 else 2
    for k in range(count):
        x0, x1 = -w + k * step + (.05 if k == 0 else .075), -w + (k + 1) * step - (.05 if k == count - 1 else .075)
        for side, ((y0, z0), (y1, z1)) in enumerate(zip(corners, corners[1:] + corners[:1])):
            for j in range(bays * 2):
                xa, xb = x0 + (x1 - x0) * j / (bays * 2), x0 + (x1 - x0) * (j + 1) / (bays * 2)
                lo, hi = ((y0, z0), (y1, z1)) if (j + side) % 2 else ((y1, z1), (y0, z0))
                tr.tube([(xa, *lo), (xb, *hi)], .0098, "truss", seg=3, _smooth=True, caps=False)
    # A soft sling round it, a shackle, and a steel to an eye in the roof.
    for x in ((-w + 1.35, 0, w - 1.35) if z < 10 else (-w + 1.9, w - 1.7)):
        e = HALF + CH + .006
        top, tie_ = TY + HALF + CH, TY + HALF + CH + .22
        for d in (-.018, .018):
            loop = [(x + d * .5, tie_, z), (x + d, top - .012, z - e), (x + d, TY - HALF - CH + .012, z - e), (x + d, TY - HALF - CH - .006, z - e + .018),
                    (x + d, TY - HALF - CH - .006, z + e - .018), (x + d, TY - HALF - CH + .012, z + e), (x + d, top - .012, z + e), (x + d * .5, tie_, z)]
            tr.tube(loop, .0115, "stage_side", seg=5)
        tr.tube([(x + .020 * math.cos(a), tie_ + .010 + .028 * math.sin(a), z) for a in [math.radians(-40 + 260 * i / 7) for i in range(8)]], .0065, "chrome", seg=5)
        tr.tube([(x - .026, tie_ - .009, z), (x + .026, tie_ - .009, z)], .0065, "chrome", seg=8)
        roof = h(x, z)
        tr.tube([(x, tie_ + .034, z), (x, roof - .05, z)], .0045, "chrome", seg=6)
        tr.lathe([(.0045, 0), (.0100, .004), (.0100, .045), (.0045, .050)], (x, tie_ + .055, z), "chrome", 8, caps=False)
        tr.lathe([(.0045, -.070), (.0140, -.060), (.0140, -.030), (.0550, -.020), (.0580, .006)], (x, roof, z), "truss", 12, caps=False)


def clamp(p, x, y, z, reach):
    """A hook over a chord of the truss at (x, y, z), with its bolt down to reach."""
    strip(p, [[(x + d, y + math.sin(a) * k, z + math.cos(a) * k) for d, k in ((-.022, .0245), (.022, .0245), (.022, .036), (-.022, .036))] for a in [math.radians(-75 + 262 * i / 5) for i in range(6)]], "housing", caps=True)
    p.box((.046, .020, .052), (x, y - .036, z + .002), "housing", bevel=0)
    p.lathe([(.007, 0), (.007, y - .036 - reach)], (x, reach, z), "chrome", 6, caps=False)
    p.tube([(x, y - .010, z - .030), (x, y - .010, z - .070)], .005, "chrome", seg=4)
    p.box((.030, .012, .006), (x, y - .010, z - .072), "chrome", bevel=0)


def moving_head(p, x, z, aim, lens):
    """Base, yoke and head, hung by a clamp on each lower chord. Gives the frame of the head, whose y is where it looks."""
    chord = TY - HALF
    base = chord - .075
    d = V(aim) - V((x, base - .36, z))
    yaw = math.degrees(math.atan2(d.x, d.z))
    pit = math.degrees(math.atan2(-d.y, math.hypot(d.x, d.z)))
    for s in (-1, 1):
        clamp(p, x, chord, z + s * HALF, base - .004)
    p.box((.075, .010, .36), (x, base - .001, z), "truss", bevel=0)
    p.box((.300, .078, .235), (x, base - .044, z), "housing", bevel=.012)
    p.box((.110, .030, .003), (x, base - .046, z + .1185), "screen_lit", bevel=0)
    p.lathe([(.086, -.022), (.090, 0)], (x, base - .082, z), "rubber", 14, caps=False)
    m, q = frame((x, base - .36, z), (0, yaw, 0))
    # The yoke: a bridge and two arms, thicker where the motors are.
    p.box((.330, .042, .125), q(0, .240, 0), "housing", (0, yaw, 0), bevel=0)
    p.lathe([(.070, 0), (.074, .022)], q(0, .258, 0), "housing", 16, caps=False)
    for s in (-1, 1):
        arm = [(-.060, .250), (.060, .250), (.056, .070), (.050, -.020), (.030, -.050), (0, -.060), (-.030, -.050), (-.050, -.020), (-.056, .070)]
        p.plate(arm, .040, q(s * .160, 0, 0), "housing", (0, yaw + 90, 0), offset=-.020)
        p.lathe([(.034, 0), (.030, .008), (0, .009)], q(s * .179, .0, 0), "truss", 14, (0, yaw, -90 * s), caps=False)
        p.lathe([(.024, 0), (.024, .030)], q(s * .118, 0, 0), "rubber", 8, (0, yaw, -90 * s), caps=False)
    hr = (90 + pit, yaw, 0)
    p.lathe([(0, -.150), (.060, -.147), (.094, -.118), (.108, -.030), (.108, .080), (.112, .086), (.112, .130), (.098, .134), (.095, .122)], q(0, 0, 0), "housing", 12, hr, caps=False)
    p.lathe([(.0955, .118), (.060, .1295), (0, .1335)], q(0, 0, 0), lens, 12, hr, caps=False)
    hm = place(q(0, 0, 0), hr)
    for k in range(2):  # Fins round the back, where the lamp sits.
        p.lathe([(.099, -.005), (.1165, -.003), (.099, -.001)], tuple(hm @ V((0, -.086 + k * .040, 0))), "housing", 12, hr, caps=False)
    # Its mains lead, and the wire that catches it if the clamps let go.
    s = 1 if x < 0 else -1
    rope(p, [(x - .13, base - .040, z - .115), (x - .155, base - .055, z - .165), (x - .19, chord - .02, z - HALF - .03), (x - .22, chord + .025, z - HALF - .004), (x - .30, chord + .029, z - HALF + .002)], .0045, steps=2, seg=4, tol=.005)
    rope(p, [(x + .13, base - .030, z - .115), (x + .16, base - .070, z - .150), (x + .20, chord - .03, z - HALF - .028), (x + .215, chord + .020, z - HALF - .012), (x + .200, chord + .027, z - HALF + .012), (x + .16, chord - .03, z - HALF + .034), (x + .13, base - .012, z - .080)], .0025, "chrome", steps=2, seg=3, tol=.005)
    return hm, yaw, pit


for i, x in enumerate((-4.6, -2.8, -.95, .95, 2.8, 4.6)):
    pink = i % 2
    hm, yaw, pit = moving_head(tr, x, 8.6, (x * .35, 0, 10.4), "neon_pink" if pink else "neon_teal")
    r.light(tuple(hm @ V((0, .30, 0))), "#ff86bd" if pink else "#7df5ea", 15, 13, kind="spot", rot=(pit, yaw, 0), angle=38)
    bmz = r.part("beam", loose=True, lm=0) if i == 0 else bmz
    bmz.lathe([(.098, .138), (1.00, 5.3)], tuple(hm.translation), "beam_pink" if pink else "beam", 24, (90 + pit, yaw, 0), caps=False)
# One lead along the chord feeds them all, and drops down at the end.
for z, w in ((8.6, 6.0), (12.6, 5.4)):
    zc, yc = z - HALF, TY - HALF + CH + .006
    rope(tr, [(-w + k * w / 9, yc + .001 * math.sin(k * 2), zc + .008 * math.sin(k * 1.7)) for k in range(19)], .0055, steps=1, seg=4, tol=.005)
for i, x in enumerate((-3.1, .55, 3.0)):
    # Round cans on the back truss, resting.
    chord = TY - HALF
    clamp(tr, x, chord, 12.6 - HALF, chord - .105)
    pz = 12.6 - HALF
    pit, yaw = 38, 180 - x * 5
    pm, pq = frame((x, chord - .30, pz), (0, yaw, 0))
    tr.tube([pq(-.118, 0, 0), pq(-.118, .150, 0), pq(-.100, .185, 0), pq(.100, .185, 0), pq(.118, .150, 0), pq(.118, 0, 0)], .0085, "housing", seg=5)
    for s in (-1, 1):
        tr.lathe([(.017, 0), (.017, .020), (.011, .024)], pq(s * .096, 0, 0), "chrome", 8, (0, yaw, -90 * s))
    cr = (90 + pit, yaw, 0)
    tr.lathe([(0, -.150), (.055, -.140), (.096, -.060), (.100, .110), (.106, .112), (.106, .120), (.097, .120), (.094, .020)], pq(0, 0, 0), "housing", 18, cr, caps=False)
    tr.lathe([(.094, .030), (.060, .042), (0, .047)], pq(0, 0, 0), "key_white", 18, cr, caps=False)
    rope(tr, [pq(0, .06, -.115), pq(.06, .20, -.10), (x + .14, chord + .015, pz - .034), (x + .20, chord + CH + .006, pz)], .0045, steps=3, seg=4, tol=.005)


def driver(p, m, cx, cy, z, R, ring=None, deep=.10, seg=36):
    """A loudspeaker let into the board at height z of the frame m."""
    at, rot = tuple(m @ V((cx, cy, z))), turn(p, m, (90, 0, 0))
    k = R / .25
    p.lathe([(R * 1.055, -.002), (R * 1.045, .009), (R * .955, .010)], at, "housing", seg, rot, caps=False)
    # The surround is half a roll of rubber; the cone falls away faster towards its middle, where a cap keeps the dust out.
    p.lathe([(R * .975, .004), (R * .930, .017 * k ** .5), (R * .885, .017 * k ** .5), (R * .845, .002)], at, "rubber", 28, rot, caps=False)
    p.lathe([(R * .845, .002), (R * .60, -deep * .54), (R * .335, -deep), (R * .235, -deep + R * .125), (0, -deep + R * .175)], at, "cone", 24, rot, caps=False)
    n_ = 4
    for i in range(n_):
        a = 2 * math.pi * (i + .5) / n_
        bolt(p, tuple(m @ V((cx + math.cos(a) * R * 1.005, cy + math.sin(a) * R * 1.005, z + .009))), rot, .8)
    if ring:
        p.lathe([(R * 1.150, -.002), (R * 1.135, .012), (R * 1.083, .012), (R * 1.068, -.002)], at, ring, seg, rot, caps=False)


def handle(p, m, a, b, out):
    """A strap handle from a to b in the frame m, standing out by the vector out."""
    a, b, out = V(a), V(b), V(out)
    pts = [a, a + out * .75 + (b - a) * .04, a + out + (b - a) * .16, b + out - (b - a) * .16, b + out * .75 - (b - a) * .04, b]
    p.tube(eased([m @ q_ for q_ in pts], .0042), .0085, "rubber", seg=6, caps=False, _smooth=True)
    for e in (a, b):
        p.lathe([(.020, -.002), (.0195, .003), (.0165, .0055), (.0100, .0065)], tuple(m @ e), "chrome", 10, _facing(m, out), caps=False)


def _facing(m, d):
    """The rotation that takes y to the direction d of the frame m."""
    d = (m.to_3x3() @ V(d)).normalized()
    return (math.degrees(math.acos(max(-1, min(1, d.y)))), math.degrees(math.atan2(d.x, d.z)), 0)


def horn(p, m, cx, cy, z, w, hh, deep, seg=6):
    """A flare, wide and low, from the board back to a throat."""
    rings = []
    for k in range(5):
        t = k / 4
        a, b_ = w / 2 * ((1 - t) ** 1.7 * .86 + .14), hh / 2 * ((1 - t) ** 1.4 * .72 + .28)
        rings.append([tuple(m @ V((cx + a * math.copysign(abs(math.cos(u)) ** .45, math.cos(u)), cy + b_ * math.copysign(abs(math.sin(u)) ** .45, math.sin(u)), z - deep * t))) for u in [2 * math.pi * (i + .5) / (seg * 4) for i in range(seg * 4)]])
    strip(p, rings, "housing", inside=True)
    p.box((w * .18, hh * .36, .006), tuple(m @ V((cx, cy, z - deep + .0005))), "rubber", turn(p, m), bevel=0)
    return [(cx + w / 2 * math.copysign(abs(math.cos(u)) ** .45, math.cos(u)), cy + hh / 2 * math.copysign(abs(math.sin(u)) ** .45, math.sin(u))) for u in [2 * math.pi * (i + .5) / (seg * 4) for i in range(seg * 4)]]


def caps_(p, m, size, k=1.0, mat="edging", skip=()):
    """Steel on the corners of a box that stands on y = 0 of m, as (wide, tall, deep)."""
    w, hh, d = size
    for sx in (-1, 1):
        for sy in (0, 1):
            for sz in (-1, 1):
                if (sx, sy, sz) not in skip:
                    corner_(p, m, (sx * w / 2, sy * hh, sz * d / 2), (sx, sy * 2 - 1, sz), .048 * k, mat, .34)


def guard(p, m, cx, cy, z, R, rings=(.68, .34), seg=24):
    """Wire over a cone: rings, a little domed, on four spokes."""
    top = lambda q_: .016 + .024 * math.sqrt(max(0, 1 - q_ * q_)) * R / .25
    for q_ in rings:
        p.tube([m @ V((cx + R * q_ * math.cos(a), cy + R * q_ * math.sin(a), z + top(q_))) for a in [2 * math.pi * i / (seg if q_ > .5 else 16) for i in range((seg if q_ > .5 else 16) + 1)]], .0028, "housing", seg=4, caps=False, _smooth=True)
    for a in (math.pi / 4, math.pi * 3 / 4):
        p.tube([m @ V((cx + R * q_ * math.cos(a), cy + R * q_ * math.sin(a), z + (top(q_) - .003 if abs(q_) < 1.04 else .009))) for q_ in (-1.045, -.96, -.55, 0, .55, .96, 1.045)], .0028, "housing", seg=4, caps=False)


def sticker(p, which, m, size=.09, mat="gig_paper", up=.0025):
    """One of the row of eight at the foot of the paper picture, on z = 0 of m."""
    x0, y0 = 4 + 80 * which, 872
    k = size / 2
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    f_ = b.faces.new([b.verts.new((x, y, up)) for x, y in ((-k, -k), (k, -k), (k, k), (-k, k))])
    for l in f_.loops:
        l[uv].uv = ((x0 + 38 - l.vert.co.x / k * 37) / 1024, 1 - (y0 + 38 - l.vert.co.y / k * 37) / 1024)
    p._take(b, mat, m, uv="keep", smooth=False)


def scrawled(p, m, long, wide, x0, x1, up=.0025):
    """A strip of the tape with writing on it, from pixel x0 to x1, on z = 0 of m."""
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    f_ = b.faces.new([b.verts.new((x * long / 2, y * wide / 2, up)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for l in f_.loops:
        u, v = .5 - l.vert.co.x / long, l.vert.co.y / wide + .5
        l[uv].uv = ((x0 + (x1 - x0) * u) / 1024, 1 - (998 - 40 * v) / 1024)
    p._take(b, "gig_paper", m, uv="keep", smooth=False)


# The house stacks: a double eighteen that breathes through a slot, a mid with a horn, and a full range on top, each set down a little askew.
for s in (-1, 1):
    sp = r.part("speakers", (s * 5.7, 0, 9.2), (0, 180 + s * 24, 0), solid=True, touch=dict(sounds=["thud_0", "thud_1"], volume=.5, pitch=.2, cooldown=.4))
    y = 0
    for k, (w, hh, d, twist) in enumerate(((1.15, 1.06, .80, -3), (1.05, .92, .72, 4), (.86, .62, .60, -6))):
        for fx in (-1, 1):
            for fz in (-1, 1):
                sp.lathe([(.028, 0), (.025, .022)], tuple(place((0, y, 0), (0, twist, 0)) @ V((fx * (w / 2 - .10), 0, fz * (d / 2 - .12)))), "rubber", 10, caps=False)
        y += .018
        m = place((0, y, 0), (0, twist, 0))
        hy = hh / 2 + (.12 if k == 0 else .02)
        iw, ih, face = cabinet(sp, m, (w, hh, d), "cab", lip=.024, deep=.05, bevel=.014, cuts=[(fx, hy, -.06, *GRIP) for fx in (-1, 1)])
        caps_(sp, m, (w, hh, d), (1.15, 1.05, .9)[k], skip=((-1, 0, -1), (1, 0, -1)))
        mid, z = hh / 2, face + .001
        frame_ = box_(-iw / 2 - .012, mid - ih / 2 - .012, iw / 2 + .012, mid + ih / 2 + .012)
        glow = ("neon_pink", "neon_teal", "neon_pink")[k]
        holes = []
        if k == 0:
            for x_ in (-.268, .268):
                driver(sp, m, x_, .720, z, .224, glow)
                guard(sp, m, x_, .720, z, .224)
                holes.append(ring_(x_, .720, .224 * .95, 36))
                slot = box_(x_ - .235, .135, x_ + .235, .355)
                holes.append(slot)
                strip(sp, [[tuple(m @ V((*c, z - d_))) for c in slot] for d_ in (0, .20)], "housing", inside=True, smooth=False)
                sp.box((.47, .22, .01), tuple(m @ V((x_, .245, z - .2015))), "rubber", turn(sp, m), bevel=0)
        elif k == 1:
            driver(sp, m, 0, .345, z, .262, glow, .12)
            guard(sp, m, 0, .345, z, .262)
            holes.append(ring_(0, .345, .262 * .95, 36))
            holes.append(horn(sp, m, 0, .765, z, .86, .20, .20))
        else:
            driver(sp, m, 0, .255, z, .186, "neon_teal", .09)
            guard(sp, m, 0, .255, z, .186, (.52,), 22)
            holes.append(ring_(0, .255, .186 * .95, 36))
            holes.append(horn(sp, m, 0, .530, z, .60, .095, .12))
        flat(sp, frame_, holes, m, "cab", z)
        for fx in (-1, 1):
            for fy in (-1, 1):
                bolt(sp, tuple(m @ V((fx * (iw / 2 - .022), mid + fy * (ih / 2 - .022), z + .0005))), turn(sp, m, (90, 0, 0)), .8)
            grip_(sp, m @ place((fx * w / 2, hy, -.06), (0, 90 * fx, 0)))
        if k == 0:
            sticker(sp, 3 if s > 0 else 1, m @ place((-s * w / 2, .30, .16), (0, -90 * s, 7)), .11)
        elif k == 1:
            scrawled(sp, m @ place((-.31 * s, .075, z), (0, 0, 3 * s)), .24, .036, 8 if s > 0 else 420, 250 if s > 0 else 660)
        # Behind, the plate that the leads go into, and on the biggest four wheels for the van.
        pm_ = m @ place((.17, hh * .55, -d / 2), (0, 180, 0))
        sp.box((.16, .16, .006), tuple(pm_ @ V((0, 0, .001))), "housing", turn(sp, pm_), bevel=.002)
        for e in (-.036, .036):
            sp.lathe([(.0165, 0), (.0165, .008), (.0120, .010), (.0120, .004), (0, .004)], tuple(pm_ @ V((e, 0, .003))), "rubber", 12, turn(sp, pm_, (90, 0, 0)), caps=False)
        if k == 0:
            for fx in (-1, 1):
                for fy in (-1, 1):
                    wm = m @ place((fx * .44, mid + fy * .36, -d / 2), (0, 180, 0))
                    sp.box((.085, .085, .008), tuple(wm @ V((0, 0, .003))), "edging", turn(sp, wm), bevel=.002)
                    for e in (-.021, .021):
                        sp.box((.004, .044, .085), tuple(wm @ V((e, 0, .045))), "edging", turn(sp, wm), bevel=0)
                    sp.lathe([(.044, -.015), (.050, -.011), (.050, .011), (.044, .015)], tuple(wm @ V((0, 0, .078))), "tape_teal", 13, turn(sp, wm, (0, 0, 90)))
        y += hh
    # A strap over the lot, from one handle of the biggest to the other, drawn up with a ratchet.
    zs = -.215
    side = [(.596, .012), (.592, 1.082), (.548, 1.10), (.542, 2.028), (.460, 2.05), (.459, 2.668)]
    line = [(x, y_) for x, y_ in side] + [(-x, y_) for x, y_ in side[::-1]]
    strip(sp, [[(x * k_, y_ + (.003 if k_ > 1 else 0) * (y_ > 2.6), zs + e) for k_, e in ((1, -.024), (1.006, -.024), (1.006, .024), (1, .024))] for x, y_ in line], "tape_teal", smooth=False)
    x_ = s * .564
    sp.box((.020, .150, .062), (x_ * 1.012, 1.42, zs), "edging", bevel=.003)
    sp.box((.012, .090, .050), (x_ * 1.035, 1.45, zs), "chrome", (0, 0, 10 * s), bevel=.003)
    sp.lathe([(.013, -.036), (.013, .036)], (x_ * 1.02, 1.375, zs), "chrome", 10, (90, 0, 0))
    sp.box((.004, .30, .046), (x_ * 1.010, 1.20, zs + .012), "tape_teal", (3, 0, 0), bevel=0)
    # Speaker leads down the back and away under the stage.
    b_ = place((0, 0, 0), (0, 0, 0))
    for k, (ya, yb) in enumerate(((.60, 1.52), (1.52, 2.30))):
        rope(sp, [b_ @ V((.18 + .02 * k, ya, (-.385, -.345)[k])), b_ @ V((.20 + .02 * k, ya + .02, -.46)), b_ @ V((.24, (ya + yb) / 2 - .1, -.48)), b_ @ V((.18, yb, -.46)), b_ @ V((.16, yb + .03, -.283 if k == 1 else -.343))], .006, steps=3, tol=.004)


def wedge(p, at, yaw, w=.58):
    """A floor monitor: it lies on its long side and shouts up at whoever is singing."""
    m, q = frame(at, (0, yaw, 0))
    side_ = [(-.235, .012), (.225, .012), (.225, .075), (-.045, .345), (-.150, .345), (-.235, .270)]
    p.plate(side_, w, q(0, 0, 0), "cab", (0, yaw - 90, 0), bevel=.010, offset=-w / 2)
    tilt = math.degrees(math.atan2(.27, .27))
    # The baffle slopes back; a frame, and a perforated sheet bowed out a little inside it.
    c = V((0, .210, .090))
    gm = m @ place(tuple(c), (-(90 - tilt), 0, 0))
    grot = turn(p, m, (-(90 - tilt), 0, 0))
    L = .355
    p.box((w - .035, L - .02, .014), tuple(gm @ V((0, 0, .004))), "housing", grot, bevel=.004)
    p.sheet(lambda u, v: gm @ V(((.5 - u) * (w - .060), (v - .5) * (L - .045), .0128 + .010 * (1 - (2 * u - 1) ** 4) * (1 - (2 * v - 1) ** 4))), 6, 5, "punched", uv_scale=((w - .060) / .064, (L - .045) / .064))
    sticker(p, (yaw + 30) % 7, m @ place((.08, .20, -.235), (0, 180, 5)), .07)
    scrawled(p, m @ place((-.14, .20, -.235), (0, 180, -3)), .13, .026, 300, 430)
    for sx in (-1, 1):
        for y_, z_ in ((.030, .210), (.030, -.220)):
            p.box((.036, .036, .036), q(sx * (w / 2 - .0155), y_ - .003, z_), "edging", (0, yaw, 0), bevel=.007)
        for sy in (-1, 1):
            bolt(p, tuple(gm @ V((sx * (w / 2 - .0245), sy * (L / 2 - .0175), .0105))), turn(p, m @ place((0, 0, 0), (-(90 - tilt), 0, 0)), (90, 0, 0)), .6)
        for zz in (-.19, .18):
            p.lathe([(.015, 0), (.013, .014)], q(sx * (w / 2 - .06), 0, zz), "rubber", 10, caps=False)
        handle(p, m, (sx * w / 2, .15, -.13), (sx * w / 2, .15, .01), (sx * .032, 0, 0))
    p.box((.004, .055, .085), q(-w / 2 - .001, .075, -.150), "truss", (0, yaw, 0), bevel=.001)
    p.lathe([(.013, 0), (.013, .008), (.009, .009), (.009, .028), (.005, .042)], q(-w / 2 - .002, .075, -.150), "rubber", 12, (0, yaw, 90))
    return q(-w / 2 - .046, .075, -.150)


mon = r.part("monitors", solid=True)
outs = [wedge(mon, (.10, TOP, 8.62), 4), wedge(mon, (-2.35, SH, 8.70), 24), wedge(mon, (2.45, SH, 8.72), -27)]  # The outer two stand short of the tiles.


# The instruments. Somebody has set them out and gone for a cup of tea.
covered = [(t_.at[0], t_.at[2]) for t_ in r.parts if t_.name.startswith("tile")]
under = lambda x, z: TOP if any(abs(x - a) < .47 and abs(z - b) < .47 for a, b in covered) else SH
wire = r.part("cables")


def cable(pts, rad=.0045, mat="cable", steps=4):
    """Lies on the stage through points of (x, z), or (x, y, z) where it leaves it."""
    rope(wire, [V(q) if len(q) == 3 else V((q[0], under(*q) + rad * .8, q[1])) for q in pts], rad, mat, steps, 4, .0018)


def coil(x, z, rad, turns, thick=.0045, away=None):
    """A spare length, dropped in loops that never quite agree."""
    a0 = rng.uniform(0, 6)
    pts = []
    for i in range(int(turns * 12) + 1):
        a = a0 + i / 12 * 2 * math.pi
        k = i / 12
        wob = rad * (1 + .10 * math.sin(k * 2.3) + .05 * math.sin(a * 2 + k))
        pts.append(V((x + .014 * math.sin(k * 1.9) + math.cos(a) * wob, under(x, z) + thick * (.9 + 1.5 * k * (.75 + .25 * math.sin(a * 1.5))), z + .014 * math.cos(k * 2.7) + math.sin(a) * wob * .93)))
    if away:
        pts += [V((q[0], under(*q) + thick * .8, q[1])) for q in away]
    wire.tube(pts, thick, "cable", seg=5)


def knob(p, at, rot, R=.011):
    p.lathe([(R, 0), (R * .90, .0115), (0, .0125)], at, "rubber", 12, rot, caps=False)


def amp(name, at, yaw, cab, head, cones, cloth, bass=False):
    """A valve head standing on its cabinet."""
    p = r.part(name, (0, 0, 0), solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.35))
    base = place(at, (0, yaw, 0))
    w, hh, d = cab
    for sx in (-1, 1):
        for sz in (-1, 1):  # Castors: a cup, a fork, a wheel.
            c = V((sx * (w / 2 - .06), 0, sz * (d / 2 - .055)))
            p.lathe([(.022, .058), (.026, .072)], tuple(base @ c), "chrome", 12)
            p.lathe([(.0255, -.009), (.0265, 0), (.0255, .009)], tuple(base @ (c + V((0, .026, 0)))), "rubber", 16, turn(p, base, (0, 0, 90)))
            for s in (-1, 1):
                p.box((.004, .050, .024), tuple(base @ (c + V((s * .0135, .042, 0)))), "chrome", (0, yaw, 0), bevel=0)

    def cased(m, size, lip, deep, cuts=()):
        iw, ih, face = cabinet(p, m, size, "tolex", lip=lip, deep=deep, bevel=.012, cuts=cuts)
        W_, H_, D_ = size
        # White piping round the cloth, and chrome on every corner that a van could find.
        a, b_ = iw / 2 - .002, ih / 2 - .002
        p.tube([m @ V((x, H_ / 2 + y, face + .010)) for x, y in ((-a, -b_), (a, -b_), (a, b_), (-a, b_), (-a, -b_))], .0035, "key_white", seg=6)
        for sx in (-1, 1):
            for sy in (0, 1):
                for sz in (-1, 1):
                    corner_(p, m, (sx * W_ / 2, sy * H_, sz * D_ / 2), (sx, sy * 2 - 1, sz), .034, "chrome", .36)
        return iw, ih, face
    m = base @ place((0, .072, 0))
    iw, ih, face = cased(m, cab, .016, .028, [(sx, hh * .60, 0, GRIP[0] * .9, GRIP[1] * .9) for sx in (-1, 1)])
    # The cloth, stretched flat, and darker where there is nothing but a loudspeaker behind it.
    cm_ = m @ place((0, hh / 2, face + .004))
    lay_ = lambda co, back=cm_.inverted(): ((back @ co).x, (back @ co).y)
    rims = [ring_(cx, cy - hh / 2, R, 28) for cx, cy, R in cones]
    flat(p, box_(-iw / 2, -ih / 2, iw / 2, ih / 2), rims, cm_, "amp_cloth", uv_all=lay_)
    for rim in rims:
        flat(p, rim, [], cm_, "amp_cloth", colour=(.50, .51, .52), uv_all=lay_)
    for sx in (-1, 1):
        grip_(p, m @ place((sx * w / 2, hh * .60, 0), (0, 90 * sx, 0)), .9)
    hw, h2, hd = head
    hm = m @ place((.012, hh, -.015), (0, 2.5, 0))
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.lathe([(.014, 0), (.012, .015)], tuple(hm @ V((sx * (hw / 2 - .06), 0, sz * (hd / 2 - .05)))), "rubber", 12)
    hm = hm @ place((0, .014, 0))
    iw, ih, face = cased(hm, head, .014, .024)
    pan = .062
    yb = h2 / 2 - ih / 2
    p.sheet(lambda u, v: hm @ V(((.5 - u) * iw, yb + pan + v * (ih - pan), face + .003 + .004 * (1 - (2 * u - 1) ** 6) * (1 - (2 * v - 1) ** 4))), 6, 4, "amp_cloth", uv_scale=(iw / .09, (ih - pan) / .09))
    p.box((iw + .002, pan, .012), tuple(hm @ V((0, yb + pan / 2, face + .003))), "chrome" if not bass else "truss", turn(p, hm), bevel=.002)
    fr = turn(p, hm, (90, 0, 0))
    for k in range(7):
        knob(p, tuple(hm @ V((iw / 2 - .085 - k * .042, yb + pan / 2, face + .009))), fr)
    jx = -iw / 2 + .035
    p.lathe([(.0085, -.001), (.0085, .004), (.0060, .009), (0, .011)], tuple(hm @ V((jx, yb + pan / 2, face + .009))), "neon_pink" if not bass else "neon_teal", 14, fr, caps=False)
    for k in range(2):
        p.lathe([(.007, -.001), (.007, .003), (.003, .004)], tuple(hm @ V((jx + .038 + k * .030, yb + pan / 2, face + .009))), "chrome", 10, fr)
        p.lathe([(.0025, 0), (.0035, .012), (0, .013)], tuple(hm @ V((jx + .038 + k * .030, yb + pan / 2, face + .009))), "chrome", 8, turn(p, hm, (70, 0, 0)), caps=False)
    sock = hm @ V((iw / 2 - .036, yb + pan / 2, face + .009))
    p.lathe([(.0095, -.001), (.0095, .003), (.0060, .0045)], tuple(sock), "chrome", 12, fr)
    out = sock + hm.to_3x3() @ V((0, 0, 1)) * .05
    p.lathe([(.0055, .002), (.0065, .006), (.0065, .030), (.0040, .044)], tuple(sock), "chrome", 10, fr)
    handle(p, hm, (-.11, h2, 0), (.11, h2, 0), (0, .034, 0))
    # The lead between head and cabinet, behind.
    rope(p, [hm @ V((.10, .07, -hd / 2 - .012)), hm @ V((.11, .06, -hd / 2 - .06)), hm @ V((.06, -.12, -hd / 2 - .10)), m @ V((.0, hh * .55, -d / 2 - .06)), m @ V((-.02, hh * .52, -d / 2 - .012))], .005, steps=4)
    p.box((.085, .085, .004), tuple(m @ V((-.02, hh * .52, -d / 2 - .001))), "chrome", (0, yaw, 0), bevel=0)
    for e, mm in ((V((-.02, hh * .52, -d / 2 - .002)), m), (V((.10, .07, -hd / 2 - .001)), hm)):
        p.lathe([(.0095, 0), (.0085, .004), (.0065, .006), (.0060, .036), (.0035, .042)], tuple(mm @ e), "chrome", 8, turn(p, mm, (-90, 0, 0)), caps=False)
    return out


gout = amp("guitar_amp", (2.20, TOP, 12.44), 186, (.74, .72, .34), (.70, .25, .24), [(sx * .165, .36 + sy * .165, .135) for sx in (-1, 1) for sy in (-1, 1)], "stage_side")
bout = amp("bass_amp", (-2.45, TOP, 12.40), 172, (.60, .60, .40), (.54, .19, .28), [(sx * .128, .30 + sy * .128, .108) for sx in (-1, 1) for sy in (-1, 1)], "grille", True)


def drum(p, m, R, depth, mat, lugs, top="skin", low="skin", seg=30):
    """A shell with a skin at each end, hoops, and the rods that pull them down. It stands along y."""
    rot = lambda d=(0, 0, 0): turn(p, m, d)
    p.lathe([(R, .012), (R, depth - .012)], tuple(m.translation), mat, seg, rot(), caps=False)
    big_ = R > .25
    for flip, head in ((0, top), (1, low)):
        e = m @ place((0, 0 if flip else depth, 0), (180 if flip else 0, 0, 0))
        er = turn(p, e)
        if big_:  # Hoops of wood, square in section, that stand proud of the skin.
            p.lathe([(R + .001, -.026), (R + .0125, -.026), (R + .0135, -.024), (R + .0135, .010), (R + .0125, .012), (R + .004, .012), (R + .004, .001)], tuple(e.translation), "shell_pink", seg, er, caps=False)
        else:  # Pressed steel: a flange that the rods pull on, a wall, and a lip turned over for the stick.
            p.lathe([(R + .001, -.019), (R + .021, -.0185), (R + .021, -.0155), (R + .0062, -.012), (R + .0058, .009), (R + .0095, .0138), (R + .003, .010), (R + .003, .001)] if not flip
                    else [(R + .001, -.019), (R + .021, -.0185), (R + .021, -.0155), (R + .0060, .013)], tuple(e.translation), "chrome", seg, er, caps=False)
        back = e.inverted()
        p.lathe([(R + .005, .001), (R * .96, .0035), (0, .0040)], tuple(e.translation), head, seg, er, caps=False, uv_all=lambda co, back=back: ((back @ co).x / R * .475 + .5, (back @ co).z / R * .475 + .5))
        if big_:  # Claws, over the wooden hoops of the biggest.
            for i in range(lugs):
                a = 2 * math.pi * (i + .5) / lugs
                cm_ = e @ place((math.sin(a) * (R + .011), .003, math.cos(a) * (R + .011)), (0, math.degrees(a), 0))
                p.box((.030, .032, .013), tuple(cm_ @ V((0, -.003, .004))), "chrome", turn(p, cm_), bevel=.004)
                p.box((.022, .006, .024), tuple(cm_ @ V((0, .012, -.006))), "chrome", turn(p, cm_), bevel=0)
    for i in range(lugs):
        a = 2 * math.pi * (i + .5) / lugs
        lm_ = m @ place((math.sin(a) * R, 0, math.cos(a) * R), (0, math.degrees(a), 0))
        for y in ((depth * .5,) if depth < .24 else (depth * .5,)):
            # Cast, and drawn out at both ends, with a washer of rubber between it and the shell.
            h2 = .029 if depth < .25 else .078
            p.lathe([(0, -h2), (.0058, -h2 + .0015), (.0088, -h2 + .010), (.0094, 0), (.0088, h2 - .010), (.0058, h2 - .0015), (0, h2)], tuple(lm_ @ V((0, y, .0105))), "chrome", 6, turn(p, lm_), scale=(1, 1, 1.25), caps=False, soft_to=60)
        p.lathe([(.0028, -.008), (.0028, depth + .008)], tuple(lm_ @ V((0, 0, .0175))), "chrome", 5, turn(p, lm_), caps=False)
        for y in ((depth + .004,) if low == "skin" and depth < .39 else (-.014, depth + .004)):
            p.lathe([(.0055, 0), (.0050, .011), (0, .0112)], tuple(lm_ @ V((0, y, .0175))), "chrome", 5, turn(p, lm_), caps=False)


def cymbal(p, m, R, bell=.024, flip=False):
    over = [(R, 0), (R * .72, R * .040), (R * .245, R * .072), (R * .205, R * .085 + bell * .35), (R * .13, R * .075 + bell), (.007, R * .085 + bell * 1.12)]
    prof = over + [(a, y - .0014) for a, y in (over[5], over[3], over[2])] + [over[0]]
    mm = m @ place((0, 0, 0), (180 if flip else 0, 0, 0))
    back = mm.inverted()
    p.lathe(prof, tuple(mm.translation), "cymbal", 40 if R > .19 else 32, turn(p, mm), caps=False, uv_all=lambda co: ((back @ co).x / R * .495 + .5, (back @ co).z / R * .495 + .5))
    return R * .085 + bell * 1.12


def tripod(p, foot, hgt, spread=.30, yaw=0, rad=.0125):
    """The bottom of a stand: a tube held up by three braced legs with rubber on their toes."""
    x, y, z = foot
    p.lathe([(rad, .045), (rad, hgt)], (x, y, z), "chrome", 12)
    p.lathe([(rad + .001, .052), (rad + .008, .065), (rad + .001, .078)], (x, y, z), "chrome", 8, caps=False)
    p.lathe([(rad + .001, .285), (rad + .009, .289), (rad + .009, .316), (rad + .001, .320)], (x, y, z), "chrome", 10, caps=False)
    for k in range(3):
        a = math.radians(yaw + 120 * k)
        dx, dz = math.sin(a), math.cos(a)
        P = lambda rr, yy, s=0: (x + dx * rr + dz * s, y + yy, z + dz * rr - dx * s)
        for s in (-.009, .009):
            p.tube([P(rad + .004, .302, s), P(spread - .02, .020, s)], .0050, "chrome", seg=5, caps=False)
            p.tube([P(rad + .004, .065, s), P(spread * .52, .166, s)], .0042, "chrome", seg=5, caps=False)
        p.tube([P(spread * .52, .160, -.016), P(spread * .52, .160, .016)], .0045, "chrome", seg=6)
        p.lathe([(.0125, 0), (.0125, .018), (0, .036)], P(spread - .012, 0), "rubber", 8, caps=False)


def upper(p, a, b, rad=.0095):
    """The thinner tube that slides out of the first, with the clutch that holds it."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    p.tube([a, b], rad, "chrome", seg=10)
    p.tube([a - d * .030, a + d * .012], rad + .0075, "chrome", seg=12)
    side = d.cross(V((0, 0, 1))).normalized()
    c = a - d * .008
    p.tube([c, c + side * .034], .0045, "chrome", seg=6)
    p.tube([c + side * .034 - d * .014, c + side * .034 + d * .014], .0055, "chrome", seg=6)


def top_off(p, m, up):
    """Felts and a wing nut, above and below a cymbal whose hole is up along y."""
    rot = turn(p, m)
    p.lathe([(.016, -.013), (.017, -.004), (.013, .001)], tuple(m @ V((0, up, 0))), "rubber", 14, rot)
    p.lathe([(.015, .001), (.016, .010), (.012, .012)], tuple(m @ V((0, up, 0))), "stage_side", 14, rot)
    p.lathe([(.0040, -.03), (.0040, .040), (0, .041)], tuple(m @ V((0, up, 0))), "chrome", 8, rot, caps=False)
    p.lathe([(.009, .013), (.0075, .024), (.0050, .026)], tuple(m @ V((0, up, 0))), "chrome", 10, rot)
    p.plate([(-.019, .032), (-.008, .016), (.008, .016), (.019, .032), (.013, .034), (0, .024), (-.013, .034)], .003, tuple(m @ V((0, up, 0))), "chrome", rot, offset=-.0015)


# The drummer faces the hall: +z here is the hall, and +x is the drummer's right.
kit_ = r.part("drums", solid=True)
km, kq = frame((.05, TOP + .009, 11.98), (0, 178, 0))
rugm, rugq = frame((.05, TOP, 11.98), (0, 175, 0))
kit_.box((2.05, .008, 1.72), rugq(0, .0045, -.13), "velvet_blue", (0, 175, 0), bevel=.003)
for e in (.90, .955):
    d_ = e - .155
    for a, b_ in (((-e, d_ - .06), (e, d_ - .06)), ((e, d_ - .06), (e, -d_ - .20)), ((e, -d_ - .20), (-e, -d_ - .20)), ((-e, -d_ - .20), (-e, d_ - .06))):
        c = ((a[0] + b_[0]) / 2, (a[1] + b_[1]) / 2)
        long_ = math.dist(a, b_) + (.014 if a[1] == b_[1] else -.014)  # they meet at the corners, and do not cross
        kit_.box((long_ if a[1] == b_[1] else .014, .002, .014 if a[1] == b_[1] else long_), rugq(c[0], .0097, c[1]), "ribbon_teal", (0, 175, 0), bevel=0)
KR, KD = .280, .40
kick = km @ place((0, KR + .013, .02), (90, 0, 0))
drum(kit_, kick, KR, KD, "shell_teal", 8, top="skin", low="skin", seg=38)
kit_.lathe([(KR * .60, .0035), (KR * .59, .0062), (KR * .53, .0062), (KR * .52, .0035)], tuple(kick @ V((0, KD, 0))), "shell_pink", 40, turn(kit_, kick), caps=False)
for s in (-1, 1):  # Spurs.
    a, b_ = kq(s * (KR - .010), .27, .33), kq(s * .395, .012, .43)
    kit_.tube([a, b_], .0065, "chrome", seg=10)
    kit_.lathe([(.022, -.004), (.022, .010), (.013, .016)], kq(s * (KR + .001), .27, .33), "chrome", 14, _facing(km, (s, 0, 0)))
    kit_.ball(.013, b_, "rubber", (1, .95, 1), 10)
# The pedal: a plate, a hinged board, two posts, an axle, a strap, and the beater on its rod.
kit_.box((.090, .006, .30), kq(0, .004, -.155), "housing", turn(kit_, km), bevel=.002)
kit_.box((.074, .008, .245), kq(0, .045, -.165), "truss", turn(kit_, km, (-14, 0, 0)), bevel=.003, segments=2)
for k in range(5):
    kit_.box((.060, .003, .008), tuple(km @ place((0, .045, -.165), (-14, 0, 0)) @ V((0, .0045, -.075 + .035 * k))), "rubber", turn(kit_, km, (-14, 0, 0)), bevel=0)
kit_.box((.070, .022, .030), kq(0, .013, -.290), "truss", turn(kit_, km), bevel=.004)
for s in (-1, 1):
    kit_.box((.012, .180, .020), kq(s * .050, .092, -.035), "truss", turn(kit_, km), bevel=.003)
kit_.tube([kq(-.060, .170, -.035), kq(.060, .170, -.035)], .0060, "chrome", seg=10)
kit_.lathe([(.020, -.007), (.023, -.004), (.023, .004), (.020, .007)], kq(0, .170, -.035), "chrome", 16, turn(kit_, km, (0, 0, 90)))
kit_.tube([kq(0, .172, -.058), kq(0, .068, -.058)], .0048, "chrome", seg=6)
kit_.tube([kq(0, .170, -.035), kq(0, .300, -.054)], .0035, "chrome", seg=8)
kit_.lathe([(.012, -.020), (.022, -.018), (.026, -.006), (.026, .006), (.022, .018), (.012, .020)], kq(0, .306, -.048), "stage_side", 18, turn(kit_, km, (84, 0, 0)))
# Two toms on one post out of the top of it.
kit_.lathe([(.034, -.006), (.036, .004), (.026, .012), (.020, .040), (.014, .042)], kq(0, KR * 2 + .012, .20), "chrome", 18, turn(kit_, km))
kit_.tube([kq(0, KR * 2, .20), kq(0, .765, .20)], .0125, "chrome", seg=12)
kit_.box((.050, .040, .036), kq(0, .765, .20), "chrome", turn(kit_, km), bevel=.008, segments=2)
for x, y, z, R, d, tilt_, sway_ in ((-.182, .690, .155, .127, .19, -16, 7), (.205, .672, .150, .152, .21, -17, -7)):
    tm = km @ place((x, y, z), (tilt_, 0, sway_))
    drum(kit_, tm, R, d, "shell_teal", 5, seg=30)
    edge_ = tm @ V((-math.copysign(R + .004, x), d * .5, .03))
    kit_.curve([kq(0, .768, .20), kq(math.copysign(.03, x), .772, .20), tuple(edge_)], .0085, "chrome", seg=10, steps=3)
    kit_.lathe([(.022, -.006), (.022, .008), (.012, .012)], tuple(edge_), "chrome", 14, _facing(tm, (-math.copysign(1, x), 0, 0)))
# The floor tom on its three legs.
FT = (.545, .215, -.27)
drum(kit_, km @ place(FT, (0, 20, 0)), .203, .375, "shell_teal", 6, seg=36)
for k in range(3):
    a = math.radians(35 + 120 * k)
    P = lambda rr, y: kq(FT[0] + math.sin(a) * rr, y, FT[2] + math.cos(a) * rr)
    kit_.curve([P(.222, .50), P(.222, .22), P(.226, .10), P(.252, .030)], .0055, "chrome", seg=8, steps=2)
    kit_.box((.026, .044, .024), P(.2185, .40), "chrome", turn(kit_, km, (0, math.degrees(a), 0)), bevel=.004)
    kit_.lathe([(.011, 0), (.013, .004), (.012, .024), (.007, .036)], P(.253, 0), "rubber", 12)
# The snare, in a basket.
SN = (-.275, .520, -.330)
snm = km @ place(SN, (-5, 0, 3))
drum(kit_, snm, .178, .135, "chrome", 6, seg=36)
tripod(kit_, kq(SN[0], 0, SN[2]), .45, .25, 25, .0115)
for k in range(3):
    a = math.radians(60 + 120 * k)
    P = lambda rr, y: tuple(snm @ V((math.sin(a) * rr, y, math.cos(a) * rr)))
    kit_.curve([kq(SN[0], .445, SN[2]), P(.10, -.032), P(.196, -.020), P(.1985, .012)], .0052, "chrome", seg=8, steps=2)
    kit_.lathe([(.008, -.010), (.0095, -.006), (.0095, .012), (.008, .016)], P(.196, -.010), "rubber", 10, turn(kit_, snm))
# Hats, crash and ride.
HH = (-.625, 0, -.17)
tripod(kit_, kq(*HH), .60, .27, -20)
upper(kit_, kq(HH[0], .60, HH[2]), kq(HH[0], .815, HH[2]))
kit_.tube([kq(HH[0], .80, HH[2]), kq(HH[0], 1.035, HH[2])], .0036, "chrome", seg=8)
kit_.lathe([(.020, -.012), (.022, -.004), (.017, .001)], kq(HH[0], .823, HH[2]), "rubber", 14, turn(kit_, km))
cymbal(kit_, km @ place((HH[0], .850, HH[2]), (1, 0, 0)), .178, .018, True)
bl = cymbal(kit_, km @ place((HH[0], .862, HH[2]), (-1.5, 0, 0)), .178, .018)
kit_.lathe([(.010, -.012), (.013, -.008), (.013, .018), (.008, .024)], kq(HH[0], .864 + bl, HH[2]), "chrome", 12, turn(kit_, km))
kit_.box((.074, .008, .235), kq(HH[0] + .010, .042, HH[2] - .16), "truss", turn(kit_, km, (-13, 6, 0)), bevel=.003, segments=2)
kit_.box((.066, .020, .026), kq(HH[0] - .002, .011, HH[2] - .275), "truss", turn(kit_, km, (0, 6, 0)), bevel=.004)
kit_.tube([kq(HH[0] + .012, .068, HH[2] - .052), kq(HH[0], .10, HH[2] - .010)], .0045, "chrome", seg=6)
for (x, z), ty, (cx, cy, cz), R, tilt_ in (((-.60, .30), 12, (-.515, 1.315, .24), .205, (-14, 0, 9)), ((.70, .20), 40, (.555, 1.030, .10), .255, (-13, 0, -8))):
    tripod(kit_, kq(x, 0, z), .62, .29, ty)
    cm_ = km @ place((cx, cy, cz), tilt_)
    # It hangs loose on its stand, and sways when it is struck.
    brass = r.part("crash" if R < .23 else "ride", tuple(cm_.translation), turn(kit_, cm_), loose=True, swing=dict(
        sounds=["MikuStage/crash" if R < .23 else "MikuStage/ride"], volume=.6, reach=18, pitch=.015, stiffness=95, damping=2.2, limit=13, push=26, margin=.02))
    bl = cymbal(brass, place((0, 0, 0)), R)
    knee = V(kq(x + (cx - x) * .12, cy - .13, z + (cz - z) * .12))
    upper(kit_, kq(x, .62, z), knee)
    kit_.ball(.019, tuple(knee), "chrome", (1, 1, 1), 10)
    end = cm_ @ V((0, bl - .035, 0))
    kit_.tube([knee + (knee - end) * .35, end], .0080, "chrome", seg=10)
    top_off(kit_, cm_, bl)
# The throne. A pair of sticks lies on the low tom.
TH = (.015, 0, -.80)
tripod(kit_, kq(*TH), .44, .24, 10, .0145)
# Vinyl drawn down over foam: a band round it, a corded seam above that and a lit one under, and a top that has been sat in.
kit_.lathe([(.060, .4250), (.150, .4275), (.1625, .4330), (.1700, .4470), (.1702, .4740), (.1668, .4850)], kq(*TH), "tolex", 36, caps=False)
kit_.lathe([(.1668, .4850), (.1682, .4915), (.1600, .5020), (.1360, .5105), (.0900, .5125), (0, .5085)], kq(*TH), "tolex", 36, caps=False, soft_to=60, colour=lambda c: (.90 + .10 * min(1, max(0, (c.y - (TOP + .009) - .49) * 60)),) * 3)
kit_.lathe([(.1660, .4825), (.1706, .4850), (.1670, .4885)], kq(*TH), "tolex", 36, caps=False, soft_to=80)
kit_.lathe([(.1630, .4310), (.1716, .4340), (.1716, .4395), (.1660, .4420)], kq(*TH), "ribbon_teal", 36, caps=False, soft_to=80)
kit_.lathe([(0, .4240), (.060, .4250)], kq(*TH), "housing", 20, caps=False)
kit_.lathe([(.024, .4020), (.026, .4060), (.026, .4160), (.052, .4200), (.054, .4250)], kq(*TH), "chrome", 16, caps=False)
for k, (yaw, off) in enumerate(((64, -.022), (71, .024))):
    c = km @ V((FT[0], FT[1] + .375 + .0125, FT[2] + off))
    stick = r.part(f"stick_{k}", tuple(c), turn(kit_, km, (90, yaw, 0)), loose=True, grab=dict(
        name="Drumstick", mass=.08, sounds=["wood_2", "wood_3"], lands="wood", home_after=40, tags_out=["Hand"], tip=[0, .197, 0], radius=.014))
    stick.lathe([(0, -.205), (.0055, -.203), (.0070, -.195), (.0072, .110), (.0040, .178), (.0034, .184), (.0050, .192), (.0044, .202), (0, .205)], (0, 0, 0), "maple", 9, caps=False)
r.spot("seat", kq(TH[0], .509, TH[2]), (0, 178, 0), name="throne")


def head_(name, m, R, up, sound, **more):
    """The skin of a drum, or whatever else sounds when it is struck."""
    r.spot("touch", tuple(m @ V((0, up, 0))), turn(kit_, m), name=name, size=[R * 1.8, .055, R * 1.8], sounds=[f"MikuStage/{x}" for x in sound],
           volume=.65, reach=18, pitch=.012, cooldown=.05, **more)


head_("snare", snm, .178, .135 + .012, ("snare_0", "snare_1"))
head_("tom_high", km @ place((-.182, .690, .155), (-16, 0, 7)), .127, .19 + .012, ("tom_high",))
head_("tom_mid", km @ place((.205, .672, .150), (-17, 0, -7)), .152, .21 + .012, ("tom_mid",))
head_("tom_low", km @ place(FT, (0, 20, 0)), .203, .375 + .012, ("tom_low",))
head_("hat", km @ place((HH[0], .872, HH[2])), .178, 0, ("hat_0", "hat_1"))
head_("kick_head", kick, KR, KD + .012, ("kick",))
r.spot("touch", kq(0, .075, -.165), turn(kit_, km), name="kick_pedal", size=[.10, .06, .28], sounds=["MikuStage/kick"], volume=.65, reach=18, pitch=.01, cooldown=.08)

# A keyboard on an X. Whoever plays it looks out over it at the hall, which is +z here, with the low notes at their left.
kb = r.part("keyboard", solid=True)
bm_, bq = frame((-1.95, TOP, 10.95), (0, 166, 0))
br = lambda d=(0, 0, 0): turn(kb, bm_, d)
for s, z in ((-1, -.020), (1, .020)):
    kb.tube([bq(-s * .30, .035, z), bq(s * .30, .795, z)], .0165, "housing", seg=12)
    kb.tube([bq(-s * .30, .026, -.20), bq(-s * .30, .026, .20)], .0165, "housing", seg=12)
    kb.tube([bq(s * .30, .797, -.150), bq(s * .30, .797, .150)], .0150, "housing", seg=12)
    for e in (-1, 1):
        kb.lathe([(.021, 0), (.022, .040), (.017, .043)], bq(-s * .30, .023, e * .206), "rubber", 12, br((90 * e, 0, 0)))
        kb.lathe([(.0175, -.035), (.0180, .035)], bq(s * .30, .797, e * .105), "rubber", 14, br((90, 0, 0)))
kb.lathe([(.030, -.040), (.032, -.036), (.032, .036), (.030, .040)], bq(0, .415, 0), "chrome", 20, br((90, 0, 0)))
kb.lathe([(.011, .040), (.011, .055), (.030, .058), (.030, .068), (0, .070)], bq(0, .415, 0), "rubber", 16, br((-90, 0, 0)), caps=False)
KY = .8155
prof = [(-.158, .004), (-.150, 0), (.150, 0), (.156, .006), (.156, .080), (.150, .086), (.022, .086), (.0, .064), (.0, .044), (-.158, .044)]
kb.plate(prof, .872, bq(0, KY, 0), "housing", br((0, -90, 0)), offset=-.436)
cheek = [(-.166, .002), (-.160, -.003), (.158, -.003), (.163, .003), (.163, .086), (.157, .092), (.018, .092), (-.012, .074), (-.150, .066), (-.166, .056)]
for s in (-1, 1):
    kb.plate(cheek, .022, bq(s * .4505, KY, 0), "maple", br((0, -90, 0)), bevel=.003, offset=-.011)
WK = .0236
for i in range(36):
    x = (i - 17.5) * WK
    kb.box((WK - .0011, .019, .150), bq(x, KY + .0535, -.0785), "key_white", br(), bevel=0)
    if i % 7 not in (2, 6) and i < 35:
        kb.box((.0125, .013, .096), bq(x + WK / 2, KY + .0690, -.0500), "rubber", br(), bevel=0, taper=.80, lean=(0, .004))
pt = KY + .086
kb.box((.150, .004, .052), bq(-.02, pt + .0010, .098), "housing", br(), bevel=.001)
kb.box((.138, .002, .040), bq(-.02, pt + .0040, .098), "screen_lit", br(), bevel=0)
for i in range(9):
    kb.lathe([(.0090, -.001), (.0088, .012), (.0060, .0145), (0, .0145)], bq(-.385 + .036 * (i % 5) + (.018 if i > 4 else 0), pt, .065 + .058 * (i // 5)), "rubber", 11, br(), caps=False)
for i in range(8):
    x = .105 + i * .038
    kb.box((.0040, .0024, .078), bq(x, pt + .0009, .086), "rubber", br(), bevel=0)
    kb.box((.0140, .010, .0095), bq(x, pt + .0050, .086 + .026 * math.sin(i * 1.7)), "key_white" if i % 3 else "tie", br(), bevel=0, taper=.7)
for i in range(12):
    kb.box((.0165, .005, .0100), bq(-.160 + (i % 2) * .021 if i < 4 else .068 if i < 6 else .068, pt + .0020, .060 + .017 * (i // 2 if i < 4 else i - 3)), "neon_teal" if i in (1, 5) else "truss", br(), bevel=0, taper=.85) if i < 8 else None
kb.box((.300, .050, .003), bq(.115, KY + .042, .1565), "cab", br(), bevel=0)  # The plate that they are in.
for x in (-.028, .258):
    bolt(kb, bq(x, KY + .042, .158), br((90, 0, 0)), .5)
for k in range(4):
    kb.lathe([(.0075, -.001), (.0075, .003), (.0040, .004)], bq(.05 + .045 * k, KY + .045, .156), "chrome", 10, br((90, 0, 0)))
for k in (0, 1):
    kb.lathe([(.0055, .002), (.0060, .006), (.0060, .030), (.0038, .040)], bq(.05 + .045 * k, KY + .045, .156), "rubber", 10, br((90, 0, 0)))
# Its foot pedal, on the boards where a foot is.
kb.box((.085, .022, .11), bq(.12, .012, -.36), "housing", br((0, 8, 0)), bevel=.005)
kb.box((.068, .007, .125), bq(.124, .036, -.385), "chrome", br((8, 8, 0)), bevel=.003, segments=2)


def smooth(points, steps=3):
    """A closed line through points."""
    out, n = [], len(points)
    for i in range(n):
        p0, p1, p2, p3 = (V(points[(i + k) % n]) for k in (-1, 0, 1, 2))
        for s in range(steps):
            f_ = s / steps
            out.append(.5 * ((2 * p1) + (p2 - p0) * f_ + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f_ * f_ + (3 * p1 - p0 - 3 * p2 + p3) * f_ ** 3))
    return out


def slab(p, m, line, z0, z1, rnd, mat, steps=(0, 90)):
    """A shape cut from a plank and rounded over at its edges."""
    n = len(line)
    area = sum(line[i].x * line[(i + 1) % n].y - line[(i + 1) % n].x * line[i].y for i in range(n))
    norm = []
    for i in range(n):
        d = (line[(i + 1) % n] - line[i - 1]).normalized()
        norm.append(V((d.y, -d.x)) * (1 if area > 0 else -1))
    rings = []
    for a in steps:
        c, s = 1 - math.sin(math.radians(a)), 1 - math.cos(math.radians(a))
        rings.append((rnd * c, z0 + rnd * s))
    rings = [(rnd + min(.006, rnd), z0)] + rings  # So that the flat of it is lit as a flat.
    rings += [(d, z1 + z0 - z) for d, z in rings[::-1]]
    strip(p, [[tuple(m @ V((*(q - k * d), z))) for q, k in zip(line, norm)] for d, z in rings], mat, caps=True)


SHAPE = [(0, 0), (.085, .006), (.150, .050), (.174, .125), (.152, .200), (.119, .258), (.126, .320), (.153, .392), (.146, .452), (.112, .462), (.078, .425), (.046, .398), (-.030, .388),
         (-.058, .372), (-.084, .394), (-.114, .408), (-.139, .374), (-.124, .305), (-.114, .240), (-.146, .172), (-.166, .102), (-.145, .044), (-.080, .008)]


def guitar(p, m, strings, scale, big, mat, guard, mounts, burst):
    """It hangs up and down here with its face to +z. The low string is on the +x side."""
    line = [V((x * big, y * big)) for x, y in smooth(SHAPE, 3)]
    slab(p, m, line, -.0215, .0215, .010, mat, (0, 30, 60, 90))
    up_, mid_ = m.to_3x3() @ V((0, 0, 1)), m @ V((0, 0, .0215))
    bmesh.ops.delete(p.bm, geom=[g for g in p.bm.faces if len(g.verts) > 8 and all(abs((v.co - mid_).dot(up_)) < 1e-4 for v in g.verts)], context="FACES_ONLY")
    # The front is a burst: nearly black where the edge rolls over, and what it is in the middle.
    round_ = [line[i] - V(((line[(i + 1) % len(line)] - line[i - 1]).y, -(line[(i + 1) % len(line)] - line[i - 1]).x)).normalized() * .0095 for i in range(len(line))]
    dark, full, pale = burst

    def front(u, v):
        q = round_[round(u * len(line)) % len(line)]
        c = V((0, max(.09 * big, min(.30 * big, q.y))))
        q = q.lerp(c, (0, .07, .16, .30, .55, .985)[round(v * 5)])
        return tuple(m @ V((q.x, q.y, .0223)))

    def burnt_in(q, inv=m.inverted()):
        q = (inv @ V(q)).xy
        t = max(0, min(1, min((q - e).length for e in round_) / (.115 * big)))
        return mix(dark, full, min(1, t / .42) ** 1.4) if t < .42 else mix(full, pale, (t - .42) / .58)
    n0 = len(p.bm.faces)
    p.sheet(front, len(line), 5, "burst", colour=burnt_in)
    p.bm.faces.ensure_lookup_table()
    p.bm.normal_update()
    top = p.bm.faces[n0:]
    if sum(g.normal.dot(m.to_3x3() @ V((0, 0, 1))) for g in top) < 0:
        bmesh.ops.reverse_faces(p.bm, faces=top)
    r_ = lambda d=(0, 0, 0): turn(p, m, d)
    at = lambda x, y, z: tuple(m @ V((x, y, z)))
    yb = .128 * big
    nut = yb + scale
    fret = lambda n: yb + scale / 2 ** (n / 12)
    end = fret(22) - .008
    wn, we = (.0215, .0285) if strings == 6 else (.0205, .0310)
    half = lambda y: we + (wn - we) * (y - end) / (nut - end)
    # Neck, fingerboard, frets, dots, nut.
    rings = []
    for y in (.345 * big, .400 * big, .43 * big, nut - .05, nut - .006, nut + .012):
        w_ = half(min(y, nut))
        deep = .021 if y > .41 * big else .012
        rings.append([at(w_ * math.cos(a), y, .0285 - deep * max(0, -math.sin(a)) ** .8 if math.sin(a) < 0 else .0285) for a in [math.radians(180 + 180 * i / 12) for i in range(13)]])
    strip(p, rings, "maple", caps=True)
    strip(p, [[at(half(y) * u, y, .0285 + .0062 * (1 if e else 0) - .0012 * u * u * (1 if e else 0)) for u, e in ((-1, 0), (-1, 1), (-.5, 1), (0, 1), (.5, 1), (1, 1), (1, 0))] for y in (end, nut)], "rosewood", caps=True)
    for n_ in range(1, 23 if strings == 6 else 21):
        y = fret(n_)
        p.box((half(y) * 2 - .001, .0022, .0026), at(0, y, .0345), "chrome", r_(), bevel=0)
    for n_ in (3, 5, 7, 9, 15, 17, 19):
        p.lathe([(.0030, 0), (0, .0004)], at(0, (fret(n_) + fret(n_ - 1)) / 2, .0346), "key_white", 10, r_((90, 0, 0)), caps=False)
    for s in (-1, 1):
        p.lathe([(.0030, 0), (0, .0004)], at(s * .011, (fret(12) + fret(11)) / 2, .0343), "key_white", 10, r_((90, 0, 0)), caps=False)
    p.box((wn * 2 - .0044, .0045, .0095), at(0, nut + .0022, .0325), "key_white", r_(), bevel=.0008)
    # The head: its low side longer, a tuner to each string.
    reach = .175 if strings == 6 else .205
    hd = [V(q) for q in ((-.0215, .006), (.0215, .006), (.0290, .030), (.0400, .055), (.0370, reach * .82), (.0200, reach + .004), (-.0050, reach), (-.0290, reach * .84), (-.0250, .070), (-.0300, .045), (-.0215, .024))]
    slab(p, m @ place((0, nut, 0)), smooth(hd, 2), .0095, .0235, .003, mat)
    posts = []
    for i in range(strings):
        t = i / (strings - 1)
        px, py = .0250 - .030 * t * .75, .040 + (reach - .066) * t
        posts.append((px, nut + py))
        p.lathe([(.0070, 0), (.0066, .0020), (.0034, .0022), (.0038, .0160), (0, .0170)], at(px, nut + py, .0233), "chrome", 10, r_((90, 0, 0)), caps=False)
        p.tube([at(px, nut + py, .0045), at(.054, nut + py, .0045)], .0022, "chrome", seg=6)
        p.box((.017, .019, .010), at(px, nut + py, .0060), "chrome", r_(), bevel=0)
        p.ball(.0085, at(.061, nut + py, .0045), "chrome", (1.15, .8, .42), 8, r_())
    # The guard, pickups, bridge, knobs and socket.
    if guard:
        p.plate([(x * big, y * big) for x, y in smooth([(.034, .385), (.060, .395), (.082, .350), (.072, .290), (.060, .215), (.030, .165), (-.030, .158), (-.078, .112), (-.118, .096), (-.128, .132), (-.098, .190), (-.074, .240), (-.074, .310), (-.050, .355), (-.034, .372)], 2)], .0035, at(0, 0, .0205), guard, r_())
    lift = .0238 if guard else .0213
    for y, ang in mounts:
        y = yb + (end - yb) * y
        gap = .0052 if strings == 6 else .0095
        p.box((gap * 2 * strings + .020, .019, .0075), at(0, y, lift + .0032), "rubber", r_((0, 0, ang)), bevel=.003, segments=2)
        for i in range(strings):
            o = (i - (strings - 1) / 2) * gap * 2
            p.lathe([(.0024, 0), (0, .0012)], at(o * math.cos(math.radians(ang)), y + o * math.sin(math.radians(ang)), lift + .0068), "chrome", 6, r_((90, 0, 0)), caps=False)
    sb = .0052 * (strings - 1) if strings == 6 else .0095 * 3
    p.box((sb * 2 + .022, .042, .0050), at(0, yb - .010, .0238), "chrome", r_(), bevel=.0015)
    for i in range(strings):
        o = sb - 2 * sb * i / (strings - 1)
        p.box((.0082, .019, .0085), at(o, yb - .004, .0300), "chrome", r_(), bevel=0)
        thick = (.0013 - .0008 * i / (strings - 1)) if strings == 6 else (.0024 - .0011 * i / 3)
        o2 = (wn - .0045) * (1 - 2 * i / (strings - 1))
        p.tube([at(o, yb - .012, .0328), at(o, yb, .0372), at(o2, nut + .002, .0374), at(posts[i][0] - .0032, posts[i][1], .0315)], thick / 2 + .0002, "chrome", seg=4)
    for k in range(2):
        c = V((-.088 - .022 * k, .134 - .030 * k)) * big
        p.lathe([(.0095, 0), (.0090, .011), (.0068, .0135), (0, .0135)], at(c.x, c.y, .0236 if guard else .0212), "rubber", 16, r_((90, 0, 0)), caps=False)
    p.lathe([(.010, 0), (.010, .002), (.0055, .003)], at(-.1435 * big, .046 * big, 0), "chrome", 12, turn(p, m, (0, 0, 128)))
    for x, y, d in ((0, 0, (0, -1, 0)), (.128 * big, .4635 * big, (0, 1, 0))):
        p.lathe([(.0045, -.003), (.0045, .008), (.0070, .010), (.0060, .013), (0, .014)], at(x, y, 0), "chrome", 12, _facing(m, d), caps=False)


def on_stand(name, at, yaw, big, scale, burnt=False, rig=None, **kw):
    p = r.part(name, at, (0, yaw, 0), **(rig or dict(solid=True)))
    lean = -11
    m = place((0, .150, .070), (lean, 0, 0))
    if not burnt:
        guitar(p, m, big=big, scale=scale, **kw)
    # A post behind it, three feet, two padded arms under the body and a fork at the neck.
    back = lambda x, y, z=-.052: tuple(m @ V((x, y, z)))
    fork = .128 * big + scale * .80
    p.tube([back(0, -.030), back(0, fork * .62)], .0115, "housing", seg=12)
    p.tube([back(0, fork * .60), back(0, fork)], .0085, "chrome", seg=10)
    p.lathe([(.0125, -.022), (.0165, -.018), (.0165, .018), (.0100, .024)], back(0, fork * .61), "rubber", 14, (lean, 0, 0))
    hub = V(back(0, -.030))
    p.ball(.021, tuple(hub), "housing", (1, 1.2, 1), 14)
    for a, reach in ((32, .30), (-32, .30), (180, .24)):
        d = V((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
        toe = V((hub.x, .013, hub.z)) + d * reach
        p.curve([hub, hub + d * .06 + V((0, -.010, 0)), toe - d * .10 + V((0, .030, 0)), toe], .0090, "housing", seg=8, steps=2)
        p.tube([toe - d * .030 + V((0, .004, 0)), toe + d * .012], .0128, "rubber", seg=10)
    for s in (-1, 1):
        y0 = -.0105 + (.0035 if s > 0 else .0055) * big
        pts = [tuple(hub + V((0, .006, 0))), back(s * .050, y0 - .006, -.045), back(s * .066, y0, -.020), back(s * .066, y0, .030), back(s * .066, y0 + .010, .043), back(s * .066, y0 + .034, .046)]
        p.curve(pts, .0065, "housing", seg=7, steps=2)
        p.curve(pts[2:], .0105, "rubber", seg=8, steps=2)
    zf = .0040
    p.curve([back(0, fork, -.052), back(0, fork, -.030), back(.012, fork, -.010), back(.031, fork, -.002), back(.036, fork, .016), back(.036, fork, .036)], .0070, "rubber", seg=7, steps=2)
    p.curve([back(0, fork, -.030), back(-.012, fork, -.010), back(-.031, fork, -.002), back(-.036, fork, .016), back(-.036, fork, .036)], .0070, "rubber", seg=7, steps=2)
    return p


on_stand("guitar", (1.42, TOP, 11.42), 158, 1.0, .648, rig=dict(solid=True, burn=dict(takes=18, burnt="guitar_burnt", flame=1.3)), strings=6, mat="shell_night", guard="pearl", mounts=((.22, 9), (.55, 0), (.88, 0)), burst=("#021012", "#0d6f6b", "#38b3a4"))
on_stand("bass", (-3.42, TOP, 11.72), 204, 1.10, .864, strings=4, mat="shell_night", guard=None, mounts=((.30, 0), (.72, 0)), burst=("#14020a", "#8c1546", "#d8407f"))

# It has been done before, at Monterey, and that one was put out as well.
own = random.Random(67)
r.mat("ash_char", "#ffffff", tex="wood", tile=.16, gloss=.28, relief=.9)  # As f.ash has it.
gb = on_stand("guitar_burnt", (1.42, TOP, 11.42), 158, 1.0, .648, burnt=True, rig=dict(loose=True))
gm_ = place((0, .150, .070), (-11, 0, 0))
# What is left of the body: eaten in from its edges, thin where it was hottest, burnt right through in one place.
o = [(-.120, .018), (-.092, -.004), (-.050, -.014), (-.012, -.010), (.030, -.017), (.072, -.004), (.108, .010), (.128, .042), (.146, .074), (.131, .098), (.124, .126), (.098, .112), (.078, .104), (.062, .134), (.047, .166),
     (.030, .158), (.026, .205), (-.024, .205), (-.026, .172), (-.050, .190), (-.063, .150), (-.076, .114), (-.106, .142), (-.121, .120), (-.151, .083), (-.132, .052)]
burnt_ = lambda x, y: max(0, min(1, .5 + 1.4 * noise.noise(V((x * 19, y * 19, 4)))))


def scorch(co):
    q_ = gm_.inverted() @ co
    grey = burnt_(q_.x, q_.y)
    rim = min(math.dist((q_.x, q_.y), e) for e in o)
    c = mix("#211b18", "#5a534d", max(0, 1 - rim / .030) * max(0, grey - .35) * 1.2)
    return c


pit = [(.040 + .021 * math.cos(a) * (1 + .3 * math.sin(3 * a)), .052 + .025 * math.sin(a)) for a in [2 * math.pi * k / 9 for k in range(9)]]
out, tris = cut_up(o, [pit])
b = bmesh.new()
rimmed = [min(math.dist(q_, e) for e in o + pit) < 1e-5 for q_ in out]
front_, back_f = ([b.verts.new((q_.x, q_.y, z_ + own.uniform(-.0015, .0015))) for q_ in out] for z_ in (.034, .004))
for tri in tris:
    b.faces.new([front_[t] for t in tri][::-1])
    b.faces.new([back_f[t] for t in tri])
for loop, base in ((len(o), 0), (len(pit), len(o))):
    for e in range(loop):
        g = (e + 1) % loop
        b.faces.new([front_[base + e], front_[base + g], back_f[base + g], back_f[base + e]])
bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
gb._take(b, "ash_char", gm_, smooth=False, colour=scorch)
# Charcoal comes up in blocks, with cracks between them.
for gx in range(9):
    for gy in range(8):
        x_, y_ = -.128 + gx * .032 + (gy % 2) * .012 + own.uniform(-.004, .004), .004 + gy * .0245 + own.uniform(-.003, .003)
        inside = all(math.dist((x_, y_), e) > .020 for e in o + pit)
        odd = sum((a[1] > y_) != (c_[1] > y_) and x_ < (c_[0] - a[0]) * (y_ - a[1]) / (c_[1] - a[1]) + a[0] for a, c_ in zip(o, o[1:] + o[:1])) % 2
        if inside and odd and math.dist((x_, y_), (.040, .052)) > .040:
            tall = own.uniform(.004, .009)
            gb.box((own.uniform(.022, .029), own.uniform(.017, .022), tall), tuple(gm_ @ V((x_, y_, .034 + tall * .35))), "ash_char", turn(gb, gm_, (own.uniform(-9, 9), own.uniform(-9, 9), own.uniform(-14, 14))), bevel=0, taper=.8, colour=scorch)
# The neck went along its edges first; half the frets have dropped out, and the head is a stump with three pegs in it.
nk = [[tuple(gm_ @ V((sx * w_ + own.uniform(-.002, .002), y_, z_))) for sx, z_ in ((-1, .034), (1, .034), (.8, .016), (-.8, .016))]
      for y_, w_ in ((.180, .026), (.250, .022), (.310, .024), (.372, .018), (.430, .021), (.490, .017), (.545, .020), (.600, .019), (.632, .024), (.668, .034), (.705, .031), (.738, .036), (.757, .020))]
strip(gb, nk, "ash_char", caps=True, smooth=False, colour=scorch)
for y_ in (.215, .262, .344, .405, .515, .566):
    gb.box((.034, .0022, .0024), tuple(gm_ @ V((own.uniform(-.002, .002), y_, .0350))), "edging", turn(gb, gm_, (0, 0, own.uniform(-5, 5))), bevel=0)
for sx, y_ in ((-1, .672), (-1, .712), (1, .694)):
    gb.tube([tuple(gm_ @ V((sx * .030, y_, .026))), tuple(gm_ @ V((sx * .052, y_ + .004, .024)))], .0030, "edging", seg=6)
    gb.ball(.0085, tuple(gm_ @ V((sx * .056, y_ + .004, .024))), "edging", (.6, 1, 1.2), 8)
gb.box((.074, .030, .007), tuple(gm_ @ V((-.004, .040, .043))), "edging", turn(gb, gm_, (6, -5, 11)), bevel=.0015)
for k in range(6):
    gb.box((.0085, .017, .006), tuple(gm_ @ V((-.031 + k * .0108, .041 + k * .0021, .0485 - k * .0004))), "chrome", turn(gb, gm_, (6, -5, 11)), bevel=0)
for k in range(5):  # The strings let go at one end, and curl.
    x_ = -.013 + k * .0065
    gb.curve([tuple(gm_ @ V(q)) for q in ((x_, .040, .050), (x_, .150, .052), (x_ + .02 * (k - 2), .27, .09 + .02 * (k % 2)), (x_ + .05 * (k - 2), .33, .15 + .02 * k), (x_ + .06 * (k - 2), .41, .12))], .0011, "chrome", seg=3, steps=3)
f.ash(r, (1.42, TOP + .001, 11.42), .24, 67, "guitar_ash")
r.parts[-1].parent = gb

# Little boxes for feet, by the microphone, joined up with short leads.
# One song in four parts, eight bars long, in D and at 132: what loop_stage hums goes with it, and takes as long. See Jam.cs.
# Whoever strikes the strings gets the chord that the song is at.
SONG = dict(tempo=132, beats=32, rounds=3)
BARS = ("g", "a", "fsm", "bm", "g", "a", "bm", "bm")


def struck():
    out = []
    for bar in range(8):
        b = bar * 4
        out += [(b, "kick", 1), (b + 2, "kick", .85), (b + 1, "snare_0", .9), (b + 3, "snare_1" if bar % 2 else "snare_0", .9)]
        out += [(b + (1.5 if bar % 2 else 2.5), "kick", .7)]
        if bar == 7:  # Round the drums, and over to the beginning.
            out = [n for n in out if n[0] < b + 2]
            out += [(b + 2, "snare_0", .8), (b + 2.25, "snare_1", .55), (b + 2.5, "tom_high", .9), (b + 2.75, "tom_high", .7), (b + 3, "tom_mid", .95), (b + 3.25, "tom_mid", .7), (b + 3.5, "tom_low", 1), (b + 3.75, "kick", .9)]
        for k in range(4 if bar == 7 else 8):
            if bar % 4 == 3 and k == 7 and bar != 7:
                out.append((b + 3.5, "hat_open", .8))
            else:
                out.append((b + k / 2, f"hat_{k % 2}", .55 if k % 2 else .8))
    return out + [(0, "crash", .8), (16, "crash", .55)]


def strummed():
    return [(bar * 4 + at_, f"strum_{c}", loud) for bar, c in enumerate(BARS) for at_, loud in ((0, .95), (1.5, .6), (2.5, .75), (3.5, .45))]


def plucked():
    out = []
    for bar, c in enumerate(BARS):
        out += [(bar * 4 + at_, f"bass_{c.rstrip('m') if c != 'fsm' else 'fs'}", loud) for at_, loud in ((0, 1), (1, .7), (1.5, .8), (2.5, .9), (3, .7), (3.5, .75))]
    return out


def played():
    """Semitones over the lowest C. The left hand holds the chord; the right has the tune."""
    held = dict(g=(19, 23, 26, 30), a=(21, 25, 28), fsm=(18, 21, 25, 28), bm=(23, 26, 30))
    out = [(bar * 4 + at_, n, loud) for bar, c in enumerate(BARS) for at_, loud in ((0, .5), (2.5, .38)) for n in held[c]]
    tune = ((0, 35), (.5, 38), (1, 42), (2, 40), (2.5, 38), (4, 37), (4.5, 40), (5, 45), (6, 42), (6.5, 40), (7, 37), (8, 33), (8.5, 37), (9, 40), (10, 42), (10.5, 40), (11, 37), (12, 38), (13, 35),
            (14, 42), (14.5, 45), (15, 42), (16, 47), (17, 45), (17.5, 42), (18, 38), (19, 40), (19.5, 42), (20, 40), (21, 37), (22, 33), (22.5, 35), (23, 37), (24, 38), (25, 42), (26, 47), (27, 45), (28, 42), (30, 40), (31, 37))
    return out + [(at_, n, .9 if at_ % 4 == 0 else .75) for at_, n in tune]


mine = lambda names: [f"MikuStage/{n}" for n in names]
part = lambda tune: [[at_, n if isinstance(n, int) else f"MikuStage/{n}", loud] for at_, n, loud in tune]
r.spot("jam", tuple(kick @ V((0, KD + .03, 0))), (0, 178, 0), name="jam_drums", text="Play", size=[.56, .56, .10], voice_at=kq(0, .75, 0), voices=9, volume=.5, reach=20,
       sounds=mine(["kick", "snare_0", "snare_1", "tom_high", "tom_mid", "tom_low", "hat_0", "hat_1", "hat_open", "crash"]), tune=part(struck()), **SONG)
for name, at_, yaw_, big_, speaker, tune, sounds, wd in (
        ("guitar", (1.42, TOP, 11.42), 158, 1.0, gout, strummed(), ["strum_" + c for c in ("g", "a", "fsm", "bm")], .075),
        ("bass", (-3.42, TOP, 11.72), 204, 1.10, bout, plucked(), ["bass_" + c for c in ("g", "a", "fs", "b")], .080)):
    gm = place(at_, (0, yaw_, 0)) @ place((0, .150, .070), (-11, 0, 0))
    r.spot("jam", tuple(gm @ V((0, .225 * big_, .045))), turn(kit_, gm), name=f"jam_{name}", on=name, text="Play", size=[.30, .42, .07], voice_at=[speaker[0], TOP + .45, speaker[2] - .2], voices=4, volume=.5, reach=20,
           sounds=mine(sounds), tune=part(tune), chords=mine([f"strum_{c}" if name == "guitar" else f"bass_{c.rstrip('m') if c != 'fsm' else 'fs'}" for c in BARS]),
           hand=dict(size=[wd, .17, .05], cooldown=.12, tags=["Hand", "Finger", "Weapon"]), **SONG)
for k in range(5):
    lit_ = r.part(f"key_lit_{k}", bq(0, KY + .07, -.08), (0, 166, 0), loose=True)
    lit_.box((.0150, .0012, .040), (0, 0, 0), "neon_teal", bevel=0)
r.spot("jam", bq(0, KY + .075, .06), (0, 166, 0), name="jam_keys", text="Play", size=[.86, .05, .16], voice_at=bq(0, KY + .1, 0), voices=10, volume=.5, reach=20,
       sounds=mine([f"tine_{6 * k}" for k in range(10)]), tune=part(played()),
       keys=dict(low=bq(-17.5 * WK, KY + .0632, -.0785), wide=WK, whites=36, lit=[f"key_lit_{k}" for k in range(5)]),
       hand=dict(size=[.86, .045, .155], at_local=[0, -.005, -.138], cooldown=.02, tags=["Finger", "Hand"]), **SONG)

pb = r.part("pedals", touch=dict(sounds=["click"], volume=.5))
pm, pq = frame((.86, TOP, 9.42), (0, 188, 0))
pr = lambda d=(0, 0, 0): turn(pb, pm, d)
for z in (-.075, .0, .075):
    pb.box((.50, .010, .050), pq(0, .032 + (z + .075) * .16, z), "housing", pr((-9, 0, 0)), bevel=.003)
for s in (-1, 1):
    pb.plate([(-.110, 0), (.110, 0), (.110, .050), (-.110, .016)], .012, pq(s * .244, .002, 0), "housing", pr((0, -90, 0)), offset=-.006)
for i, (mt, w_) in enumerate((("ribbon_teal", .066), ("tie", .072), ("key_white", .066), ("shell_teal", .110))):
    x = (.185, .090, -.005, -.125)[i]
    bm2 = pm @ place((x, .0372, 0), (-9, 0, 0))
    b2 = lambda d=(0, 0, 0): turn(pb, bm2, d)
    pb.box((w_, .036, .118), tuple(bm2 @ V((0, .018, 0))), mt, b2(), bevel=.005, segments=2)
    for sx in ((0,) if i < 3 else (-.028, .028)):
        pb.lathe([(.0085, 0), (.0085, .003), (.0065, .004), (.0060, .011), (0, .0115)], tuple(bm2 @ V((sx, .036, -.038))), "chrome", 14, b2(), caps=False)
        pb.lathe([(.0030, -.001), (.0030, .002), (0, .0035)], tuple(bm2 @ V((sx, .036, -.014))), "neon_pink" if i % 2 else "neon_teal", 8, b2(), caps=False)
    for k in range(2 if i < 3 else 4):
        knob(pb, tuple(bm2 @ V(((k - (.5 if i < 3 else 1.5)) * .026, .036, .034))), b2(), .0080)
    if i:
        px = (.185, .090, -.005, -.125)[i - 1] - (.033, .036, .033)[i - 1]
        rope(pb, [pq(px + .003, .058, .02), pq((px + x + w_ / 2) / 2, .069, .034), pq(x + w_ / 2 - .003, .058, .02)], .0035, steps=5)

# The box all the microphones and wedges come home to.
sb_ = r.part("stage_box", solid=True, touch=dict(sounds=["metal_1", "metal_3"], volume=.4))
sm, sq = frame((-4.55, SH, 11.62), (0, 104, 0))
sr = lambda d=(0, 0, 0): turn(sb_, sm, d)
sb_.plate([(-.115, .010), (.115, .010), (.115, .060), (.030, .165), (-.115, .165)], .46, sq(0, 0, 0), "housing", sr((0, -90, 0)), bevel=.006, offset=-.23)
fm = sm @ place((0, .1125, .0725), (-39, 0, 0))
fr_ = lambda d=(0, 0, 0): turn(sb_, fm, d)
for i in range(12):
    x, y = -.175 + (i % 6) * .070, -.030 + .058 * (i // 6)
    e = tuple(fm @ V((x, y, .0005)))
    sb_.box((.026, .031, .002), tuple(fm @ V((x, y, .0008))), "truss", fr_(), bevel=0)
    sb_.lathe([(.0115, 0), (.0108, .0045), (.0092, .0018)], e, "chrome", 12, fr_((90, 0, 0)), caps=False)
    sb_.lathe([(.0094, .0036), (0, .0037)], e, "rubber", 12, fr_((90, 0, 0)), caps=False)
    if i in (1, 3, 4, 8):
        sb_.lathe([(.0090, .002), (.0092, .030), (.0070, .034), (.0052, .058)], e, "chrome", 12, fr_((90, 0, 0)))
for s in (-1, 1):
    handle(sb_, sm, (s * .23, .10, -.075), (s * .23, .10, .015), (s * .030, 0, 0))
# Cheeks of folded steel screwed on to its ends, a strip of tape over each row with somebody's hand on it, and a hood where the thick lead goes in.
for s in (-1, 1):
    sb_.plate([(-.121, .004), (.121, .004), (.121, .064), (.0335, .1715), (-.121, .1715)], .0030, sq(s * .2325, 0, 0), "truss", sr((0, -90, 0)), bevel=.001, offset=-.0015)
    for y, z in ((.026, -.100), (.026, .098), (.146, -.100), (.146, .012)):
        bolt(sb_, sq(s * .2342, y, z), sr((0, 0, -90 * s)), .75)
for y in (-.0045, .0525):
    scrawled(sb_, fm @ place((0, y, 0)), .405, .014, 4 + (y > 0) * 300, 430 + (y > 0) * 300, up=.0016)
for x in (-.216, .216):
    for y in (-.052, .056):
        bolt(sb_, tuple(fm @ V((x, y, .0004))), fr_((90, 0, 0)), .7)
for i in (1, 3, 4, 8):  # A ring of colour on each lead, so that one can tell at the other end which it is.
    e = tuple(fm @ V((-.175 + (i % 6) * .070, -.030 + .058 * (i // 6), .0005)))
    sb_.lathe([(.0094, .013), (.0099, .0135), (.0099, .0195), (.0094, .020)], e, ("neon_teal", "tie", "key_white")[i % 3], 12, fr_((90, 0, 0)), caps=False)
plug = lambda i: fm @ V((-.175 + (i % 6) * .070, -.030 + .058 * (i // 6), .055))
# Where every lead goes.
off = lambda i: fm @ V((-.175 + (i % 6) * .070, -.036 + .058 * (i // 6), .13)) + V((0, -.05, 0))
cable([tuple(plug(1)), tuple(off(1)), (-4.24, 11.80), (-4.22, 10.9), (-3.72, 9.9), (-3.05, 9.15), tuple(V(outs[1]) + V((-.10, -.055, .06))), outs[1]])
cable([tuple(plug(3)), tuple(off(3)), (-4.19, 11.66), (-4.12, 10.7), (-3.5, 9.60), (-2.8, 9.27), (-1.7, 9.12), (-.95, 8.86), (-.52, 8.60), tuple(V(outs[0]) + V((-.09, -.06, .02))), outs[0]])
cable([tuple(plug(4)), tuple(off(4)), (-4.17, 11.54), (-4.02, 10.5), (-3.36, 9.46), (-2.7, 9.18), (-1.5, 9.05), (-.3, 8.99), (.7, 8.95), (1.4, 8.72), (1.88, 8.62), tuple(V(outs[2]) + V((-.11, -.06, .0))), outs[2]])
kj = [bm_ @ V((.05 + .045 * k, KY + .045, .194)) for k in (0, 1)]
cable([tuple(plug(8)), tuple(off(8)), (-4.20, 11.40), (-3.9, 10.90), (-3.0, 10.72), (-2.2, 10.56), tuple(bm_ @ V((.07, .30, .245))), tuple(bm_ @ V((.055, KY + .02, .235))), tuple(kj[0])])
cable([tuple(kj[1]), tuple(bm_ @ V((.10, KY + .02, .235))), tuple(bm_ @ V((.11, .28, .25))), (-2.13, 10.62), (-2.62, 10.60), (-3.1, 10.86)], .004)
gp = pq(-.180, .058, .02)
cable([gp, tuple(V(gp) + pm.to_3x3() @ V((-.05, -.01, 0))), (1.16, 9.44), (1.55, 9.70), (1.95, 10.5), (1.85, 11.2), (1.92, 11.75), (2.12, 12.0), tuple(gout + V((0, -.42, -.10))), tuple(gout + V((0, -.02, -.012))), tuple(gout)])
gi = pq(.218, .058, .02)
cable([gi, tuple(V(gi) + pm.to_3x3() @ V((.05, -.01, 0))), (.50, 9.52), (.44, 9.95), (.72, 10.50), (.95, 10.72)])
coil(1.02, 10.80, .115, 2.8)
cable([tuple(bout), tuple(bout + V((0, -.02, -.012))), tuple(bout + V((-.02, -.38, -.10))), (-2.30, 11.92), (-2.60, 11.55), (-2.86, 11.40)])
coil(-2.92, 11.30, .125, 3.1)


# What is taped down, and what is only lying about.
sk = r.part("stage_marks", lm=0)
own = random.Random(83)


def stuck(p, x, y, z, yaw, long, wide, mat):
    p.box((long, .0022, wide), (x, y + .0014, z), mat, (0, yaw, 0), bevel=0)


for k in range(2, 23):  # Pale tape along the lip, so that nobody walks off it.
    if k in (7, 15):
        continue
    (x, z), (x1, z1) = front(.085, 24)[k], front(.085, 24)[k - 1]
    stuck(sk, x, SH, z, -math.degrees(math.atan2(z1 - z, x1 - x)), own.uniform(.15, .22), .046, "tape_white")
for x, z, yaw, mat in ((0, 10.34, 0, "tape_pink"), (1.12, 10.24, 28, "tape_teal"), (-2.75, 10.06, -20, "tape_white"), (3.62, 10.62, 12, "tape_pink"), (-3.86, 10.2, 40, "tape_teal")):  # Where to stand.
    stuck(sk, x, under(x, z), z, yaw, .22, .024, mat)
    m = place((x, 0, z), (0, yaw, 0)) @ V((0, 0, .062))
    stuck(sk, m.x, under(x, z), m.z, yaw, .024, .10, mat)
for x, z, yaw in ((-3.72, 9.90, 58), (-2.80, 9.27, 78), (-1.70, 9.12, 96), (.70, 8.95, 90), (1.95, 10.50, 18), (-3.36, 9.46, 50), (-3.0, 10.72, 98), (-4.22, 10.90, 6)):  # Over the leads.
    y = under(x, z)
    m = place((x, y, z), (0, yaw, 0))
    sk.sheet(lambda u, v, m=m: m @ V(((u - .5) * .22, .0016 + .0105 * max(0, 1 - abs(u - .5) * 6) ** .7, (v - .5) * .050)), 6, 1, "gaffer")
for which, x, z, yaw in ((4, -.62, 8.84, 8), (5, 2.02, 9.02, -24), (4, .98, 12.62, 170)):  # What they are going to play.
    bill(sk, which, place((x, under(x, z), z), (-90, yaw, 0)), .21, (0, 0, .015, 0), "gaffer", (3, 3), (1, 2, 3))

mc = r.part("multicore", lm=0)
RAMP = V((-4.90, 0, 6.32)), V((-4.93, 0, 8.14))
way_ = (RAMP[1] - RAMP[0]).normalized()
ry = math.degrees(math.atan2(way_.x, way_.z))
for k in range(2):  # Two lengths of rubber with a lid, where people cross.
    c = RAMP[0] + way_ * (.915 * k)
    mc.plate([(-.155, 0), (.155, 0), (.155, .006), (.072, .044), (.058, .044), (.058, .038), (-.058, .038), (-.058, .044), (-.072, .044), (-.155, .006)], .90, tuple(c), "rubber", (0, ry + (1.2 if k else 0), 0))
    mc.box((.110, .010, .894), tuple(c + way_ * .45 + V((0, .042, 0))), "ramp_lid", (0, ry + (1.2 if k else 0), 0), bevel=.003)
    for j in range(9):
        for s in (-1, 1):
            m = place(tuple(c), (0, ry + (1.2 if k else 0), 0)) @ place((s * .113, .0265, .06 + j * .0975), (0, 0, -24.6 * s))
            mc.box((.060, .006, .030), tuple(m.translation), "rubber", turn(mc, m), bevel=0)
mc.curve([(-4.74, .34, 5.98), (-4.77, .336, 6.05), (-4.84, .27, 6.12), (-4.88, .05, 6.17), (-4.90, .014, 6.25), tuple(RAMP[0] + V((0, .016, .05)))], .0125, "cable", seg=7, steps=3)
mc.curve([tuple(RAMP[1] + V((0, .016, -.04))), (-4.90, .013, 8.45), (-4.72, .013, 8.95), (-4.76, .013, 9.45), (-4.86, .030, 9.66), (-4.905, .30, 9.712), (-4.905, .74, 9.712), (-4.895, .872, 9.735), (-4.84, SH + .014, 9.90), (-4.72, SH + .013, 10.5), (-4.80, SH + .013, 11.2), (-4.74, SH + .04, 11.58), (-4.66, SH + .06, 11.645)], .0125, "cable", seg=7, steps=4)

# The crowd's floor: the line that they are asked to stay behind, a mend, a cross where a camera stands, and paper that fell last night.
fk = r.part("floor_marks", lm=0)
x = -3.3
while x < 3.3:
    z = 5.42 + .150 * max(0, abs(x) - .7) ** 2 * .35
    if own.random() > .14:
        stuck(fk, x, 0, z, -math.degrees(math.copysign(math.atan(.105 * max(0, abs(x) - .7)), x)) + own.gauss(0, .6), own.uniform(.24, .37), .048, "line_paint")
    x += .385
for k, (x, z, yaw, ln) in enumerate(((2.05, 3.10, 74, .62), (2.10, 3.08, 71, .66), (2.15, 3.09, 77, .55))):
    fk.box((ln, .0020, .050), (x, .0012 + .0021 * k, z), "gaffer", (0, yaw, 0), bevel=0)
for a in (43, 135):
    fk.box((.30, .0020, .048), (-.92, .0012 + (.0021 if a > 90 else 0), 3.95), "tape_pink", (0, a, 0), bevel=0)
for k in range(150):
    if k < 110:
        x, z = own.gauss(0, 2.0), own.gauss(6.5, 1.0)
        y = 0
        if not 3.2 < z < SZ + 1.4 - 2.8 * math.sqrt(max(0, 1 - (min(5.1, abs(x)) / 5.2) ** 2)) - .06 or abs(x) > 4.4 or x < -2.6 and z > 7.2:
            continue
    else:
        x, z = own.uniform(-3.9, 3.9), own.uniform(8.3, 12.2)
        if z < SZ + 1.4 - 2.8 * math.sqrt(1 - (abs(x) / 5.2) ** 2) + .12:
            continue
        y = under(x, z)
    m = place((x, y + .0045, z), (0, own.uniform(0, 360), 0)) @ place((0, 0, 0), (own.gauss(0, 7), 0, own.gauss(0, 7)))
    curl, L_, W_ = own.uniform(.001, .008), own.uniform(.024, .036), own.uniform(.009, .013)
    fk.sheet(lambda u, v, m=m, curl=curl, L_=L_, W_=W_: m @ V(((u - .5) * W_ * 2, curl * abs(2 * v - 1), (v - .5) * L_ * 2)), 1, 2, ("tape_teal", "tape_pink", "tape_white")[k % 3])
# A towel that somebody left on the rail.
TX = V((2.05, 1.02, 6.05 + .0455 * (1.35 / .55) ** 2))
tm = place(tuple(TX), (0, -math.degrees(math.atan(.0455 * 2 * 1.35 / .55 / .55)), 0))


def towel(u, v):
    s_ = (v - .42) * .62
    a = s_ / .0385  # wide enough for the rail to bend under it
    if abs(a) < math.pi / 2:
        y, z = .0385 * math.cos(a), .0385 * math.sin(a)
    else:
        y, z = -(abs(s_) - .0605), math.copysign(.0385 + .010 * math.sin(u * 9 + abs(s_) * 6) * min(1, (abs(s_) - .05) * 8), s_)
    return tm @ V(((u - .5) * (.34 - .05 * abs(s_)) + .02 * s_, y + .012 * math.sin(u * 5) * (v > .8), z))


fk.sheet(towel, 8, 14, "linen", both=True)


def flight_case(p, m, size, lid=None, catches=()):
    """Black board in aluminium, with balls on its corners. It stands on y = 0 of m. lid: how high it opens, and catches
    where, along the front and the back."""
    w, hh, d = size
    e, CATCH = .028, (.086, .080)
    hy = hh * .50 if lid else hh * .62
    for s in (-1, 1):
        flat(p, box_(-d / 2 + .003, .003, d / 2 - .003, hh - .003), [rounded(*GRIP, .018, at=(0, hy))], m @ place((0, 0, 0), (0, 90 * s, 0)), "cab", w / 2 - .003)
        grip_(p, m @ place((s * (w / 2 - .003), hy, 0), (0, 90 * s, 0)))
        fm_ = m @ place((0, 0, 0), (0, 0 if s > 0 else 180, 0))
        flat(p, box_(-w / 2 + .003, .003, w / 2 - .003, hh - .003), [rounded(*CATCH, .012, at=(x, lid)) for x in catches], fm_, "cab", d / 2 - .003)
        for y, turn_ in ((hh - .003, -90), (-.003, 90)):
            if s > 0:
                p._take(_board(w - .006, d - .006), "cab", m @ place((0, y if turn_ < 0 else .003, 0), (turn_, 0, 0)), smooth=False)
        for x in catches:  # A dish over the joint, and a butterfly in it to turn.
            lm_ = fm_ @ place((x, lid, d / 2 - .003))
            dish(p, lm_, (.114, .106), CATCH, .012, "edging", .012)
            tip = lm_ @ place((0, 0, 0), (0, 0, 14 * math.copysign(1, x) * s))
            p.plate([(-.031, -.010), (-.026, -.014), (-.008, -.006), (.008, -.006), (.026, -.014), (.031, -.010), (.031, .010), (.026, .014), (.008, .006), (-.008, .006), (-.026, .014), (-.031, .010)], .0045, tuple(tip @ V((0, 0, -.0035))), "chrome", turn(p, tip))
            p.lathe([(.0095, -.012), (.0095, .0035), (.006, .0050), (0, .0050)], tuple(lm_.translation), "chrome", 10, turn(p, lm_, (90, 0, 0)), caps=False)
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                stud(p, tuple(lm_ @ V((sx * .050, sy * .046, .0022))), turn(p, lm_, (90, 0, 0)), .0038)
        if lid:  # Tongue and groove, all the way round between the catches.
            edge = [-w / 2 + e] + [q_ for x in sorted(x for x in catches) for q_ in (x - .057, x + .057)] + [w / 2 - e]
            for x0, x1 in zip(edge[::2], edge[1::2]):
                p.box((x1 - x0, .030, .005), tuple(fm_ @ V(((x0 + x1) / 2, lid, d / 2 - .0025))), "edging", turn(p, fm_), bevel=0)
                p.box((x1 - x0, .0035, .003), tuple(fm_ @ V(((x0 + x1) / 2, lid, d / 2 - .0005))), "rubber", turn(p, fm_), bevel=0)
            p.box((.005, .030, d - 2 * e), tuple(m @ V((s * (w / 2 - .0025), lid, 0))), "edging", turn(p, m), bevel=0)
            p.box((.003, .0035, d - 2 * e), tuple(m @ V((s * (w / 2 - .0005), lid, 0))), "rubber", turn(p, m), bevel=0)
    for a in (-1, 1):
        for b_ in (-1, 1):
            p.box((w, e, e), tuple(m @ V((0, hh / 2 + a * (hh - e) / 2, b_ * (d - e) / 2))), "edging", turn(p, m), bevel=.0022)
            # The uprights and the short ones stop under the balls, short of the long ones.
            p.box((e, hh - .052, e), tuple(m @ V((a * (w - e) / 2, hh / 2, b_ * (d - e) / 2))), "edging", turn(p, m), bevel=.0022)
            p.box((e, e, d - .052), tuple(m @ V((a * (w - e) / 2, hh / 2 + b_ * (hh - e) / 2, 0))), "edging", turn(p, m), bevel=.0022)
            for s in (0, 1):
                corner_(p, m, (a * w / 2, s * hh, b_ * d / 2), (a, s * 2 - 1, b_), .046, "chrome", .42)
    # Rivets, a hand apart, down the middle of what can be seen of each length.
    n_ = round((w - .10) / .115)
    for k in range(n_ + 1):
        x = -w / 2 + .064 + (w - .128) * k / n_
        for s in (-1, 1):
            stud(p, tuple(m @ V((x, hh, s * (d - e) / 2))), turn(p, m), .0042)
            stud(p, tuple(m @ V((x, hh - e / 2, s * d / 2))), turn(p, m, (90 * s, 0, 0)), .0042)
    for s in (-1, 1):
        for k in range(3):
            y = .070 + (hh - .14) * k / 2
            for b_ in (-1, 1):
                stud(p, tuple(m @ V((s * (w - e) / 2, y, b_ * d / 2))), turn(p, m, (90 * b_, 0, 0)), .0042)
                stud(p, tuple(m @ V((s * w / 2, y, b_ * (d - e) / 2))), turn(p, m, (0, 0, -90 * s)), .0042)


def _board(w, d):
    b = bmesh.new()
    b.faces.new([b.verts.new((x * w / 2, y * d / 2, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return b


# The desk: a rack on wheels with a tray on it, and in that a mixer whose every knob has been somewhere. desk.py knows where.
DA = (-5.05, .323, 5.50)
ds = r.part("mixing_desk", solid=True, smooth_angle=62, touch=dict(sounds=["click", "tink_1"], volume=.35))
base, _ = frame(DA, (0, 17, 0))
flight_case(ds, base @ place((0, .095, .02)), (.60, .56, .52))
for sx in (-1, 1):
    for sz in (-1, 1):
        c = V((sx * .24, 0, .02 + sz * .20))
        ds.lathe([(.040, -.014), (.044, -.010), (.044, .010), (.040, .014)], tuple(base @ (c + V((0, .044, 0)))), "rubber", 14, turn(ds, base, (0, 25 * sx * sz, 90)))
        ds.box((.052, .012, .066), tuple(base @ (c + V((0, .089, 0)))), "edging", turn(ds, base, (0, 25 * sx * sz, 0)), bevel=0)
        for e in (-1, 1):
            ds.box((.004, .052, .034), tuple(base @ place(tuple(c), (0, 25 * sx * sz, 0)) @ V((e * .021, .063, 0))), "edging", turn(ds, base, (0, 25 * sx * sz, 0)), bevel=0)
P_ = lambda px, py: desk.uv(px, py)
back_y = .095 + .56 - .040
for x0, y0, x1, y1 in desk.UNITS:  # What is in the rack, facing whoever stands there.
    tall = .0445 * (y1 - y0) / 60
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    f_ = b.faces.new([b.verts.new((x, y, 0)) for x, y in ((-.24, -tall), (.24, -tall), (.24, 0), (-.24, 0))])
    for l in f_.loops:
        l[uv].uv = P_(x0 + (x1 - x0) * (.5 - l.vert.co.x / .48), y0 - l.vert.co.y / tall * (y1 - y0))
    um = base @ place((0, back_y, -.2465), (0, 180, 0))
    ds._take(b, "desk_top", um, uv="keep", smooth=False)
    ds.box((.48, tall - .002, .012), tuple(um @ V((0, -tall / 2, -.0084))), "housing", turn(ds, um), bevel=0)
    if tall > .06:
        for s in (-1, 1):
            ds.tube([um @ V((s * .222, -tall / 2 + y, z)) for y, z in ((-.030, 0), (-.030, .026), (.030, .026), (.030, 0))], .0045, "chrome", seg=6, caps=False)
    back_y -= tall + .0025
ds.box((.48, back_y - .13, .004), tuple(base @ V((0, (back_y + .125) / 2, -.2440))), "punched", turn(ds, base), bevel=0)
tray = base @ place((0, .6565, 0))
for sz in (-1, 1):
    ds.box((.94, .125, .014), tuple(tray @ V((0, .0625, sz * .318))), "cab", turn(ds, base), bevel=0)
    ds.box((.955, .024, .028), tuple(tray @ V((0, .121, sz * .318))), "edging", turn(ds, base), bevel=.004)
for sx in (-1, 1):
    ds.box((.014, .125, .64), tuple(tray @ V((sx * .464, .0625, 0))), "cab", turn(ds, base), bevel=0)
    ds.box((.028, .024, .6075), tuple(tray @ V((sx * .464, .1205, 0))), "edging", turn(ds, base), bevel=.004)
    handle(ds, tray, (sx * .471, .058, -.070), (sx * .471, .058, .070), (sx * .024, 0, 0))
    for sz in (-1, 1):
        corner_(ds, tray, (sx * .478, .133, sz * .332), (sx, 1, sz), .046, "chrome", .42)
        corner_(ds, tray, (sx * .471, 0, sz * .325), (sx, -1, sz), .040, "chrome", .36)
ds.box((.93, .014, .63), tuple(tray @ V((0, .0095, 0))), "cab", turn(ds, base), bevel=0)
top_ = base @ place((0, .790, -.255), (-8, 0, 0))
tp = lambda x, y, z=0.0: top_ @ V((x - desk.WIDE / 2, z, y))
tr_ = turn(ds, top_)
ds.box((desk.WIDE, .055, desk.DEEP), tuple(tp(desk.WIDE / 2, desk.DEEP / 2, -.0300)), "housing", tr_, bevel=.004)
side = [(-.012, -.075), (desk.DEEP + .012, -.105), (desk.DEEP + .012, .012), (desk.DEEP - .010, .022), (.16, .020), (-.004, .008), (-.012, -.002)]
for s in (-1, 1):
    cm = top_ @ place((s * (desk.WIDE / 2 + .010), 0, 0), (0, -90, 0))
    ds.plate(side, .020, tuple(cm @ V((0, 0, -.010))), "maple", turn(ds, cm), bevel=.003)
ds.sheet(lambda u, v: tp(desk.WIDE * (.002 + .996 * u), desk.DEEP * (.004 + .992 * v)), 1, 1, "desk_top", uv_at=(.002, 1 - desk.PANEL[3] * .996 / 1024), uv_scale=(.996, desk.PANEL[3] * .992 / 1024))
for x, y, cap, twist, rad in desk.KNOBS:
    c, back = tp(x, y), top_.inverted()
    cs, sn = math.cos(math.radians(twist)), math.sin(math.radians(twist))
    cx, cy = desk.CAPS[cap]

    def lay(co, c0=back @ c, back=back, cs=cs, sn=sn, cx=cx, cy=cy, k=desk.CAP * 1.25 / rad):
        d_ = back @ V(co) - c0
        return P_(cx + (d_.x * cs - d_.z * sn) * k, cy - (d_.x * sn + d_.z * cs) * k)
    ds.lathe([(rad, .0005), (rad * .84, .0125), (0, .0130)], tuple(c), "desk_top", 8, tr_, caps=False, uv_all=lay)
for x, at_ in desk.FADERS:
    y = desk.FADER[0] + (desk.FADER[1] - desk.FADER[0]) * at_
    ds.box((.0125, .012, .024), tuple(tp(x, y, .0075)), "desk_top", tr_, bevel=0, taper=.72, uv_all=P_(*desk.FLAT["cap" if x < desk.MASTER else "mute"]))
    ds.box((.0094, .0016, .0020), tuple(tp(x, y, .0140)), "desk_top", tr_, bevel=0, uv_all=P_(*desk.FLAT["line"]))
for (i, y), on in desk.MUTES.items():
    x = (desk.STRIPS + desk.GROUPS)[i]
    ds.box((.012, .005 if on else .008, .008), tuple(tp(x, y, .002)), "desk_top", tr_, bevel=0, taper=.85, uv_all=P_(*desk.FLAT["lit" if on else "grey"]))
    ds.box((.0070, .007, .007), tuple(tp(x - .004, desk.SOLO, .002)), "desk_top", tr_, bevel=0, taper=.85, uv_all=P_(*desk.FLAT["grey"]))
x0, x1 = desk.STRIPS[0] - desk.PITCH / 2, desk.GROUPS[-1] + desk.PITCH / 2
scrawled(ds, top_ @ place(((x0 + x1) / 2 - desk.WIDE / 2, 0, .0165), (-90, 180, 0)) @ place((0, 0, 0), (0, 0, 180)), x1 - x0, .020, 4, 1020, .0028)
pen = tp(.66, .036, .0062)
ds.lathe([(0, -.058), (.0055, -.057), (.0055, .012), (.0062, .014), (.0062, .058), (0, .059)], tuple(pen), "tie", 8, turn(ds, top_, (90, 62, 0)), caps=False)
sticker(ds, 0, base @ place((-.297, .52, .20), (0, -90, -8)), .10)
sticker(ds, 7, base @ place((-.297, .24, .02), (0, -90, 14)), .08)
sticker(ds, 2, base @ place((.03, .44, .277), (0, 0, 5)), .16)
sticker(ds, 5, base @ place((-.14, .30, .277), (0, 0, -9)), .12)
for k in range(9):  # The plugs behind it, and the leads that go in at the top of the rack.
    x = -.32 + k * .055
    a = top_ @ V((x, -.030, desk.DEEP + .001))
    ds.lathe([(.0095, 0), (.0090, .030), (.0050, .046)], tuple(a), "chrome" if k % 3 else "rubber", 8, turn(ds, top_, (90, 0, 0)), caps=False)
    rope(ds, [a + (top_.to_3x3() @ V((0, 0, .046))), a + base.to_3x3() @ V((.004, -.012, .064)), base @ V((x * .8, .74, .345)), base @ V((x * .4 + .20, .632, .330))], .0038, steps=2, seg=4)
ds.box((.24, .075, .068), tuple(base @ V((.16, .60, .314))), "housing", turn(ds, base), bevel=.005)
rope(ds, [base @ V((.16, .585, .340)), base @ V((.165, .52, .372)), base @ V((.21, .40, .345)), base @ V((.26, .10, .340)), base @ V((.24, .014, .37)), V((-4.74, .338, 5.99))], .0125, steps=4, seg=7)

dl = r.part("desk_lamp", tuple(tp(.765, .490, 0)), lamp=dict(bulb="desk_bulb", light=dict(colour="#ffdca8", power=.35, reach=1.3, at=[-.10, .16, -.16], bulb=.03)), loose=True)
r.mat("desk_bulb", "#fff1d6", glow="#ffd79a", power=.9)
back = lambda x, y, z: top_.to_3x3() @ V((x, y, z))
neck = [back(0, 0, 0), back(0, .10, .012), back(-.03, .20, -.01), back(-.10, .245, -.09), back(-.13, .225, -.16)]
dl.lathe([(.009, -.002), (.009, .022), (.005, .026)], (0, 0, 0), "chrome", 10, tr_, caps=False)
dl.curve(neck, .0042, "housing", seg=6, steps=4)
d_ = (neck[-1] - neck[-2]).normalized()
dl.lathe([(.0045, -.006), (.0125, .004), (.0135, .060), (.0115, .061), (.0105, .046)], tuple(neck[-1]), "housing", 12, _facing(Matrix(), d_ + V((0, -.55, 0))), caps=False)
dl.lathe([(.0112, .044), (.0070, .054), (0, .056)], tuple(neck[-1]), "desk_bulb", 12, _facing(Matrix(), d_ + V((0, -.55, 0))), caps=False)

peg = tray @ V((.471, .085, -.20))
ds.tube([peg, tray @ V((.520, .088, -.20))], .006, "chrome", seg=7)
hp = r.part("headphones", tuple(tray @ V((.500, .092, -.20))), (0, 17, 0), grab=dict(name="Headphones", mass=.25, home_after=40, sounds=["cloth_1"], lands="soft"), touch=dict(sounds=["key_1", "key_3"], volume=.2, cooldown=1))
HB = lambda a, d=0: V((0, -.088 + (.088 - d) * math.sin(a), (.080 - d * .92) * math.cos(a)))
# A strap of spring steel in a sleeve, and under it a pad, sewn across every two fingers.
arc_ = [math.radians(-10 + 200 * j / 16) for j in range(17)]
strip(hp, [[tuple(HB(a, d) + V((sx, 0, 0))) for sx, d in ((-.0140, 0), (-.0140, .0032), (.0140, .0032), (.0140, 0))] for a in arc_], "housing", caps=True, soft_to=50)
rings = []
for j in range(19):
    a = math.radians(26 + 128 * j / 18)
    full = (.72 if j % 3 == 0 else 1) * min(1, .30 + min(j, 18 - j) * .35)
    rings.append([tuple(HB(a, .0030 + d * full) + V((sx * (.86 + .14 * full), 0, 0))) for sx, d in ((-.0165, 0), (-.0175, .0045), (-.0115, .0092), (.0115, .0092), (.0175, .0045), (.0165, 0))])
strip(hp, rings, "tolex", caps=True, soft_to=60)
for s in (-1, 1):
    cup = (0, -.150, s * .100)
    way = (-90 * s, 0, 0)
    # An arm that slides out of the sleeve, a fork round the cup, and a pin at each end of it.
    hp.box((.0105, .046, .0022), (0, -.0975, s * .0815), "chrome", (s * 7, 0, 0), bevel=.0008)
    hp.box((.018, .016, .0085), (0, -.0890, s * .0800), "housing", (s * 7, 0, 0), bevel=.002)
    fork = [(.0455 * math.cos(a), -.150 + .0455 * math.sin(a), s * (.1045 - .012 * max(0, math.sin(a)) ** 2)) for a in [math.radians(180 * j / 10) for j in range(11)]]
    hp.tube(fork, .0026, "chrome", seg=5, _smooth=True)
    for e in (-1, 1):
        hp.lathe([(.0050, -.0060), (.0050, .0030), (.0036, .0042), (0, .0046)], (e * .0430, -.150, s * .1045), "chrome", 10, (0, 0, -90 * e), caps=False)
    # The shell: a dome with a dish pressed in it and three grooves, and a seam where its halves meet.
    hp.lathe([(.0085, -.0060), (.0100, -.0072), (.0170, -.0072), (.0180, -.0084), (.0262, -.0072), (.0330, -.0025), (.0366, .0080), (.0366, .0118), (.0356, .0132), (.0366, .0148), (.0366, .0200)], cup, "shell_teal", 22, way, caps=False)
    hp.lathe([(.0086, -.0064), (.0074, -.0078), (0, -.0082)], cup, "shell_pink", 12, way, caps=False)
    # The cushion: fat, sewn on, creased by an ear, with thin cloth over the works.
    hp.lathe([(.0372, .0185), (.0414, .0220), (.0426, .0310), (.0385, .0398), (.0330, .0415), (.0268, .0388), (.0234, .0310), (.0232, .0270)], cup, "tolex", 20, way, caps=False, wobble=.05)
    hp.lathe([(.0236, .0275), (0, .0262)], cup, "gaffer", 14, way, caps=False)
# Its lead: a cuff, a coil that has been stretched, and a plug with a ring round it.
hp.lathe([(.0040, .004), (.0036, -.010), (.0024, -.020)][::-1], (0, -.1880, .110), "rubber", 8, caps=False)
lead = [V((0, -.206, .110)), V((.004, -.226, .108)), V((.010, -.238, .098))]
for j in range(37):
    a = j * 2 * math.pi / 6
    lead.append(V((.012 + .0052 * math.cos(a), -.242 - .022 * math.sin(math.pi * j / 36) + .0052 * math.sin(a), .092 - .098 * j / 36)))
lead += [V((.010, -.252, -.016)), V((.008, -.272, -.020))]
hp.tube(lead, .0017, "cable", seg=3, _smooth=True)
hp.lathe([(.0024, .004), (.0046, -.002), (.0046, -.022), (.0034, -.025)][::-1], (.008, -.272, -.020), "housing", 10, caps=False)
hp.lathe([(.0030, -.0248), (.0030, -.036), (.0024, -.0364), (.0024, -.0376), (.0030, -.038), (.0030, -.050), (.0016, -.0535), (0, -.0545)][::-1], (.008, -.272, -.020), "chrome", 10, caps=False)

# By the booth, a case for a table: two cans on it, and the pass of somebody who has gone to look for the band.
CT = (4.24, 0, 5.84)
ct = r.part("case_table", solid=True, smooth_angle=62, touch=dict(sounds=["cabinet_1", "wood_1"], volume=.4))
cm, _ = frame(CT, (0, -54, 0))
flight_case(ct, cm @ place((0, .018, 0)), (.78, .40, .48), .297, (-.22, .22))
for sx in (-1, 1):
    for sz in (-1, 1):
        ct.lathe([(.024, 0), (.021, .022)], tuple(cm @ V((sx * .33, 0, sz * .19))), "rubber", 10, caps=False)
sticker(ct, 3, cm @ place((-.20, .4150, .10), (-90, 24, 0)), .16)
sticker(ct, 1, cm @ place((.27, .4150, -.12), (-90, -35, 0)), .13)
sticker(ct, 4, cm @ place((.02, .16, .2370), (0, 0, 6)), .13)
sticker(ct, 7, cm @ place((-.20, .14, .2370), (0, 0, -8)), .10)
sticker(ct, 5, cm @ place((-.387, .10, .15), (0, -90, -10)), .10)
ps = cm @ place((.05, .4150, .03), (-90, -28, 0))
sticker(ct, 0, ps, .070, up=.0062)
ct.box((.080, .108, .0036), tuple(ps @ V((0, -.006, .0020))), "key_white", turn(ct, ps), bevel=0)
ct.curve([tuple(ps @ V(q)) for q in ((0, .046, .003), (.012, .075, .003), (.075, .11, .003), (.15, .06, .003), (.17, -.04, .003), (.10, -.10, .003), (.085, -.02, .005), (.04, .10, .005), (-.004, .078, .003), (0, .046, .003))], .0024, "ribbon_teal", seg=4, steps=4)
def soda_(c, which, crushed, n_=20):
    """A drawn can: printed sheet from the shoulder to the foot, a rolled rim, a scored lid and a ring to pull. crushed: somebody
    has had it, and squeezed."""
    prof = [(.0258, .0035), (.0330, .0130), (.0331, .030), (.0331, .052), (.0331, .074), (.0331, .0985), (.0318, .1065), (.0272, .1172)]
    if crushed:
        prof[2:6] = [(.0331, .030), (.0331, .046), (.0331, .058), (.0331, .070), (.0331, .086), (.0331, .0985)]
    # Squeezed round the middle, and the top sits lower for it and has tipped over.
    lid = place((.0025, .1080, -.002), (-7, 0, 6)) @ Matrix.Translation((0, -.1172, 0)) if crushed else Matrix()
    runs = [0]
    for a, b_ in zip(prof, prof[1:]):
        runs.append(runs[-1] + math.dist(a, b_))

    def skin(u, v):
        k = round(v * (len(prof) - 1))
        rad, y = prof[k]
        a = 2 * math.pi * round(u * n_) / n_
        if crushed:
            dent = .34 * math.exp(-((y - .062) / .022) ** 2)
            rad *= 1 - dent * (.50 + .50 * math.cos(2 * a + y * 30)) - .16 * dent * math.cos(5 * a + y * 60)
            q_ = V((rad * math.cos(a), y, rad * math.sin(a)))
            return q_.lerp(lid @ q_, max(0, min(1, (y - .034) / .064)))
        return rad * math.cos(a), y, rad * math.sin(a)
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    nv = len(prof) - 1
    grid = [[b.verts.new(skin(j / n_, k / nv)) for k in range(nv + 1)] for j in range(n_)]
    for j in range(n_):
        for k in range(nv):
            f_ = b.faces.new([grid[j][k], grid[j][k + 1], grid[(j + 1) % n_][k + 1], grid[(j + 1) % n_][k]])
            for l, (a, c_) in zip(f_.loops, ((j, k), (j, k + 1), (j + 1, k + 1), (j + 1, k))):
                l[uv].uv = (a / n_, (.5 if which == 0 else 0) + .5 * runs[c_] / runs[-1])
    c._take(b, "can", Matrix(), uv="keep", soft_to=32 if crushed else 70)
    lt = lambda rot=(0, 0, 0): turn(c, lid, rot)
    lq = lambda *v: tuple(lid @ V(v))
    c.lathe([(.0, .0085), (.017, .0070), (.0225, .0015), (.0240, 0), (.0252, .0010), (.0262, .0042)], (0, 0, 0), "edging", n_, caps=False)
    c.lathe([(.0268, .1165), (.0278, .1200), (.0262, .1216), (.0248, .1198), (.0238, .1156), (.0215, .1174), (0, .1174)], lq(0, 0, 0), "edging", n_, lt(), caps=False)
    # The mouth, pushed in along its score, with a bead pressed round it; the ring that did it, on its rivet, not quite flat again.
    hole = [(.0088 * math.cos(a), .0112 + .0072 * math.sin(a)) for a in [2 * math.pi * k / 12 for k in range(12)]]
    c.prism(hole, .0006, lq(0, .1172, 0), "rubber", lt())
    c.tube([lq(x * 1.16, .1176, .0112 + (z - .0112) * 1.18) for x, z in hole + hole[:1]], .0006, "edging", seg=4, caps=False)
    pull = lid @ place((0, .1186, 0), (7, 0, 0))
    ring_o = [(.0074 * math.cos(a) * (1.06 if math.sin(a) > 0 else 1), -.0075 + .0125 * math.sin(a)) for a in [2 * math.pi * k / 12 for k in range(12)]]
    ring_i = [(.0050 * math.cos(a), -.0122 + .0052 * math.sin(a)) for a in [2 * math.pi * k / 8 for k in range(8)]]
    out, tris = cut_up(ring_o, [ring_i])
    for y, way in ((.0011, 1), (0, -1)):
        b = bmesh.new()
        vs = [b.verts.new((q_.x, y, q_.y)) for q_ in out]
        for tri in tris:
            f_ = b.faces.new([vs[t] for t in tri])
            f_.normal_update()
            if f_.normal.y * way < 0:
                f_.normal_flip()
        c._take(b, "chrome", pull, smooth=False)
    for loop, way in ((ring_o, 1), (ring_i[::-1], 1)):
        b = bmesh.new()
        lo, hi = ([b.verts.new((x, y, z)) for x, z in loop] for y in (0, .0011))
        for e in range(len(loop)):
            g = (e + 1) % len(loop)
            b.faces.new([lo[e], hi[e], hi[g], lo[g]])
        c._take(b, "chrome", pull)
    c.lathe([(.0026, .0008), (.0022, .0020), (0, .0023)], tuple(pull.translation), "edging", 8, turn(c, pull), caps=False)


for i, (x, z, name) in enumerate(((-.05, -.12, "Melon soda"), (.16, .14, "Peach soda"))):
    at_ = tuple(cm @ V((x, .4152, z)))
    for gone_ in (0, 1):
        c = r.part(("soda", "soda_empty")[gone_] + ("_b" if i else ""), at_, **(dict(loose=True) if gone_ else dict(edible=dict(drink=True, cold=True, stages=["soda_empty" + ("_b" if i else "")], returns=45, name=name), loose=True)))
        soda_(c, i, gone_)

# The leek, a real one: a beard of roots, a white shank, and leaves folded round each other that open into a fan.
def leek(p, s=1, at=(0, 0, 0), rot=(0, 0, 0), leaves=7, nu=6, nv=9, roots=9, seg=13, held=False):
    m = place(at, rot, s)
    back = m.inverted()
    q = lambda *v: tuple(m @ V(v))
    pick = r.random

    def paint(co):
        c = back @ V(co)
        d = c.y + abs(c.x) * .55
        stops = ((-.33, "#cdbf9c"), (-.305, "#dcd5bb"), (-.26, "#e0dec9"), (-.08, "#dbe0bf"), (.0, "#cbd8a0"), (.09, "#98b95c"), (.19, "#528a38"), (.34, "#1f6338"), (.60, "#0e4434"))
        # Fine lines run the length of it, and there is earth yet at the foot.
        a_ = math.atan2(c.z, c.x)
        vein = 1 - .10 * max(0, math.sin(a_ * 9 + c.y * 3)) * min(1, max(0, c.y + .30) * 5) - .28 * max(0, min(1, (-.300 - c.y) / .03)) * (.5 + noise.noise(V((c.x * 160, c.z * 160, 3))))
        for (a, ca), (b_, cb) in zip(stops, stops[1:]):
            if d <= b_:
                return tuple(k_ * vein for k_ in mix(ca, cb, max(0, (d - a) / (b_ - a))))
        return mix(stops[-1][1], stops[-1][1], 0)
    p.lathe([(0, -.330), (.012, -.329), (.020, -.322), (.0235, -.306), (.0225, -.288), (.0198, -.262), (.0186, -.180), (.0184, -.080), (.0188, .010), (.0186, .080), (.0160, .150), (.0100, .200)],
            q(0, 0, 0), "leek", seg, rot, scale=s, caps=False, colour=paint)
    if held:  # The outer skin stops short, and is split down one side.
        for y0, y1, r_, a0, wide in ((-.262, .040, .0204, .4, 5.7),):
            def skin_(u, v, y0=y0, y1=y1, r_=r_, a0=a0, wide=wide):
                a = a0 + (u - .5) * wide
                y = y0 + (y1 - y0) * v + .016 * math.sin(a * 2 + a0) * (v > .9) - .03 * (v < .1) * abs(2 * u - 1) ** 3 * -1
                rr = r_ + .0012 + .0006 * (v > .9) + .0004 * math.sin(a * 5 + v * 7)
                return q(rr * math.sin(a), y, rr * math.cos(a))
            p.sheet(skin_, 11, 3, "leek_leaf", colour=lambda co: tuple(k_ * .94 for k_ in paint(co)))
    for i in range(roots):
        a, a2 = pick.uniform(0, 6.28), pick.uniform(-.5, .5)
        r0, ln = pick.uniform(.003, .016), pick.uniform(.025, .060)
        p.curve([q(r0 * math.cos(a), -.324, r0 * math.sin(a)), q((r0 + ln * .35) * math.cos(a), -.328 - ln * .45, (r0 + ln * .35) * math.sin(a)), q((r0 + ln * .55) * math.cos(a + a2), -.326 - ln, (r0 + ln * .55) * math.sin(a + a2))],
                [.0014 * s, .0011 * s, .0005 * s], "leek", seg=4, steps=2, caps=False, colour="#e6dcc2")
    for i in range(leaves):
        side = 1 if i % 2 else -1
        t0 = i / (leaves - 1)
        y0, rad = .012 + .021 * i, .0184 - .0004 * i
        out, long_ = (1.12 - .98 * t0) * pick.uniform(.9, 1.08), (.40 + .10 * math.sin(math.pi * t0)) * pick.uniform(.92, 1.06)
        droop, twist = (1 - t0) * .55, pick.uniform(-.22, .22)
        spine, x, y = [], 0.0, y0
        for j in range(nv + 1):
            t = j / nv
            th = out * (1 - math.cos(math.pi * min(1, t * 1.15))) / 2 + droop * t ** 2.2
            spine.append((x, y, th))
            x, y = x + math.sin(th) * long_ / nv, y + math.cos(th) * long_ / nv

        def leaf(u, v, spine=spine, side=side, rad=rad, twist=twist):
            j = min(nv, round(v * nv))
            x, y, th = spine[j]
            t = j / nv
            e = min(1, t / .42)
            e = e * e * (3 - 2 * e)
            fan = 2.75 + (.50 - 2.75) * e
            w = (2 * 2.75 * rad) * (1 - e) + .064 * e
            w *= 1 - .97 * max(0, (t - .45) / .55) ** 1.7
            rho = w / (2 * fan)
            al = (u - .5) * 2 * fan
            n_ = V((math.cos(th), -math.sin(th), 0))
            keel = V((x, y, 0)) + n_ * (rad * (1 - .6 * t) + .0026 * min(1, t * 9))
            c = keel - n_ * rho * (1 - math.cos(al)) * (1 + .5 * e) + V((0, 0, rho * math.sin(al)))
            c.z += twist * (t ** 2) * .22 + .004 * math.sin(t * 17 + u * 5) * e
            return q(side * c.x, c.y, c.z)
        p.sheet(leaf, nu, nv, "leek_leaf", colour=paint)


for i, (x, z, yaw) in enumerate(((-1.35, 9.62, 74), (1.62, 9.16, -52), (.6, 5.2, 28))):
    y = (TOP if z > 7 else 0) + .0262
    l = r.part("leek", (x, y, z), (90, yaw, 0), grab=dict(name="Leek", mass=.25, tags_out=["Weapon", "ConsumableFood"], sounds=["rustle_1"], lands="soft", tip=[0, 0, 0], radius=.22), touch=dict(sounds=["rubber_1", "bite"], volume=.3, burst="notes", count=2))
    leek(l, nv=10, seg=16, held=True)
# The great leek turns under a little motor in the roof, on a steel through its middle.
LS = (-4.9, 5.35, 4.9)
sg = r.part("leek_sign", LS, idle=dict(spin=[0, 26, 0], period=5), lm=0)
leek(sg, 3.0, (0, 0, 0), (0, 0, 24), nu=4, nv=8, roots=7, seg=14)
roof = h(LS[0], LS[2]) - LS[1]
nip = lambda y: tuple(place((0, 0, 0), (0, 0, 24), 3.0) @ V((0, y, 0)))
for y in (-.20, -.015):  # Two bands round the shank, a bridle from each, and a ring over the balance.
    sg.lathe([(.0600, -.022), (.0635, -.020), (.0635, .020), (.0600, .022)], nip(y), "chrome", 24, (0, 0, 24), caps=False)
hang = V((0, .80, 0))
sg.tube([V(nip(-.20)) + V((0, .062, 0)), hang], .0035, "chrome", seg=6)
sg.tube([V(nip(-.015)) + V((0, .066, 0)), hang], .0035, "chrome", seg=6)
sg.tube([hang + V((.020 * math.cos(a), .016 + .020 * math.sin(a), 0)) for a in [2 * math.pi * k / 14 for k in range(15)]], .0045, "chrome", seg=6, caps=False)
sg.tube([hang + V((0, .034, 0)), V((0, roof - .130, 0))], .0040, "chrome", seg=8)
sg.lathe([(.010, 0), (.012, .003), (.012, .030), (.006, .036)], (0, roof - .165, 0), "chrome", 12)
tr.lathe([(.012, -.135), (.045, -.132), (.062, -.120), (.066, -.040), (.090, -.030), (.095, .010)], (LS[0], h(LS[0], LS[2]), LS[2]), "housing", 24, caps=True)

# Something to wave: a long tray on trestles, with a comb to keep them from rolling away.
RK, RY = (3.3, 0, 3.7), -32
rk = r.part("stick_rack", RK, (0, RY, 0), solid=True, touch=dict(sounds=["tink_1", "tink_3"], volume=.4))
rk.box((1.30, .030, .478), (0, .745, 0), "cab", bevel=.008, segments=2)
sticker(rk, 6, place((-.42, .7602, -.185), (-90, 190, 0)), .075)
for z in (-.243, .243):
    rk.box((1.32, .058, .014), (0, .762, z), "cab", bevel=.004)
    rk.box((1.28, .010, .004), (0, .772, z + math.copysign(.0085, z)), "neon_teal" if z > 0 else "neon_pink", bevel=.001)
for x in (-.653, .653):
    rk.box((.014, .058, .474), (x, .7615, 0), "cab", bevel=.004)
for s in (-1, 1):
    for a, b_ in (((s * .46, .732, -.03), (s * .56, .016, -.26)), ((s * .46, .732, .03), (s * .56, .016, .26))):
        rk.tube([a, b_], .0140, "truss", seg=14)
        rk.lathe([(.019, 0), (.020, .028), (.0145, .034)], (b_[0], 0, b_[2]), "rubber", 12)
    rk.tube([(s * .52, .302, -.170), (s * .52, .302, .170)], .0085, "truss", seg=12)
    rk.box((.050, .014, .20), (s * .46, .7255, 0), "truss", bevel=.003)
rk.tube([(-.52, .302, 0), (.52, .302, 0)], .0085, "truss", seg=12)
for z in (-.13, .10):
    rk.box((1.24, .018, .022), (0, .768, z), "rubber", bevel=.004)
    for i in range(9):
        rk.lathe([(.0060, 0), (.0055, .021), (0, .024)], (-.5715 + i * .143, .775, z), "chrome", 12, caps=False)
m = place(RK, (0, RY, 0))
for i in range(8):
    c = i % 2
    mt = "neon_teal" if c else "neon_pink"
    g = r.part("glowstick", tuple(m @ V((-.5 + i * .143, .7925, .0))), (90, RY + rng.uniform(-3, 3), 0), grab=dict(name="Glowstick", mass=.1, sounds=["click"], lands="wood", home_after=60), flash=dict(slot=mt, colour="#e0fffb" if c else "#ffd0e6", power=1.0, fade=.8, sounds=[], burst="notes", count=1))
    g.lathe([(0, -.175), (.0135, -.172), (.0150, -.160), (.0150, -.146), (.0133, -.143), (.0135, -.060), (.0155, -.056), (.0155, -.043), (.0130, -.040)], (0, 0, 0), "housing", 14, caps=False)
    for k in range(1):
        g.lathe([(.0132, -.0025), (.0149, 0), (.0132, .0025)], (0, -.122 + k * .016, 0), "rubber", 16, caps=False)
    g.lathe([(.0052, -.001), (.0048, .0026), (0, .0034)], (0, -.074, -.0128), "key_white", 10, (-90, 0, 0), caps=False)
    g.lathe([(.0126, -.042), (.0128, .175), (.0114, .199), (.0070, .2125), (0, .2162)], (0, 0, 0), mt, 14, caps=False)

# The crowd's side: rails to lean on, a riser to be tall on, a seat for the shy.
rl = r.part("rails", solid=True)
for s in (-1, 1):
    line = [V((s * (.7 + k * .55), 1.02, 6.05 + .13 * k * k * .35)) for k in range(6)]
    low_ = [V((q.x, .50, q.z)) for q in line]
    d0, d1 = (line[0] - line[1]).normalized(), (line[5] - line[4]).normalized()
    # The top rail turns down at each end and comes back as the lower one, in one piece.
    turn_ = lambda q, d: [q + d * .10 + V((0, -.02, 0)), q + d * .165 + V((0, -.10, 0)), q + d * .175 + V((0, -.26, 0)), q + d * .165 + V((0, -.42, 0)), q + d * .10 + V((0, -.50, 0))]
    loop = [line[0]] + line[1:] + turn_(line[5], d1) + low_[::-1] + turn_(line[0], d0)[::-1] + [line[0]]
    spine = eased(loop, .0013)
    rl.tube(spine, .0240, "truss", seg=12, _smooth=True, caps=False)
    ends_ = [line[0].lerp(line[1], .25), line[4].lerp(line[5], .75)]
    lo, hi = sorted(q.x for q in ends_)
    top_ = [q for q in spine if q.y > 1.0]
    cross = lambda x: next(a.lerp(b_, (x - a.x) / (b_.x - a.x)) for a, b_ in zip(top_, top_[1:]) if min(a.x, b_.x) <= x <= max(a.x, b_.x) and abs(a.x - b_.x) > 1e-6)
    grip = [cross(lo)] + sorted((q for q in top_ if lo + .004 < q.x < hi - .004), key=lambda q: q.x) + [cross(hi)]  # The same line as the rail in it.
    rl.tube(grip, .0285, "rubber", seg=12, _smooth=True)
    for k in (0, 2, 5):
        x, _, z = line[k]
        rl.lathe([(.0210, .010), (.0210, .985)], (x, 0, z), "truss", 14, caps=False)
        rl.lathe([(.087, 0), (.085, .012), (.032, .014), (.0215, .030)], (x, 0, z), "truss", 20, caps=False)
        for j in range(3):
            a = .78 + j * math.pi / 1.5
            bolt(rl, (x + .062 * math.cos(a), .011, z + .062 * math.sin(a)), (0, j * 17, 0), 1.0)
        rl.lathe([(.0215, -.040), (.0290, -.034), (.0290, .034), (.0215, .040)], (x, .50, z), "truss", 12, caps=False)
        rl.lathe([(.0215, -.060), (.0305, -.046), (.0310, .0)], (x, 1.005, z), "truss", 12, caps=False)

rz = r.part("riser", solid=True)
PL = [(-6.2, 4.0), (-4.1, 3.4), (-3.7, 5.6), (-6.4, 6.6)]
mid_ = V((sum(q[0] for q in PL) / 4, sum(q[1] for q in PL) / 4))
draw = lambda d: [tuple(mid_ + (V(q) - mid_) * (1 - d / (V(q) - mid_).length)) for q in PL]
rz.prism(draw(.055), .275, (0, 0, 0), "stage_side", bevel=.004)
rz.prism(PL, .042, (0, .275, 0), "stage_black", bevel=.010)
rz.prism(draw(.13), .008, (0, .315, 0), "stage_side", bevel=.003)
q_ = draw(.035)
rz.tube([(x, .262, z) for x, z in q_ + q_[:1]], .0125, "neon_teal", seg=8, caps=False)
for a, b_ in zip(PL, PL[1:] + PL[:1]):
    ln = math.dist(a, b_)
    for k in range(3):
        t = (k + .5) / 3
        x, z = draw(.050)[PL.index(a)][0] * (1 - t) + draw(.050)[PL.index(b_)][0] * t, draw(.050)[PL.index(a)][1] * (1 - t) + draw(.050)[PL.index(b_)][1] * t
        rz.box((.030, .24, .014), (x, .121, z), "stage_black", (0, math.degrees(math.atan2(-(b_[1] - a[1]), b_[0] - a[0])), 0), bevel=0)

# The booth: a plinth, two fat seats, and a back of upright rolls that bends round.
BA, BY = (5.2, 0, 5.3), -62
bo = r.part("booth", BA, (0, BY, 0), solid=True)
rolls = 13
way = [V((.915, .47)), V((.915, -.02))] + [V((.565 + .35 * math.cos(a), -.02 - .35 * math.sin(a))) for a in [math.pi / 2 * i / 10 for i in range(1, 11)]] + [V((0, -.37))]
way += [V((-q.x, q.y)) for q in way[-2::-1]]
runs = [0]
for a, b_ in zip(way, way[1:]):
    runs.append(runs[-1] + (b_ - a).length)


def on_way(d):
    """Where it is, that far along the line of the back."""
    d = max(0, min(runs[-1], d))
    k = next(k for k in range(1, len(runs)) if d <= runs[k] + 1e-9)
    return way[k - 1].lerp(way[k], (d - runs[k - 1]) / (runs[k] - runs[k - 1]))


def round_plan(d, n=22):
    """The shape of it on the floor, drawn in by d."""
    out = []
    for k in range(n + 1):
        s_ = runs[-1] * k / n
        t = (on_way(s_ + .05) - on_way(s_ - .05)).normalized()
        q = on_way(s_) + V((-t.y, t.x)) * (.075 - d)
        out.append((q.x, .415 - d if k in (0, n) else q.y))
    return out


bo.prism(round_plan(.055), .085, (0, 0, 0), "stage_black")
bo.prism(round_plan(.0), .170, (0, .085, 0), "velvet_blue", bevel=.022)
bo.tube([(x, .078, z) for x, z in round_plan(.045) + round_plan(.045)[:1]], .0100, "neon_pink", seg=8, caps=False)
SHADE = {}
shade = lambda co: (SHADE.get(tuple(round(q_, 3) for q_ in co), .85),) * 3


def said(at, tone):
    SHADE[tuple(round(q_, 3) for q_ in at)] = tone
    return at


def seat_(s):
    """A loose seat: a box of foam with a crown on it, a cord round it above and below, and the hollow where people sit."""
    W_, D_, X_, Z_ = .846, .735, s * .4285, .062
    tilt = place((X_, 0, Z_), (0, s * .8, s * .3))
    line = lambda k: rounded(W_ - 2 * k, D_ - 2 * k, max(.02, .085 - k * .8), 5)
    rows = [(.012, .250, .55), (.0, .275, .72), (-.007, .318, .86), (-.006, .355, .92), (.0, .392, .80), (.006, .404, .72), (.030, .430, .96), (.085, .4535, 1.02), (.190, .4660, 1.02), (.300, .4660, .98)]
    rings = []
    for k, y, tone in rows:
        ring = []
        for x, z in line(k):
            sink = .012 * math.exp(-((x / .20) ** 2 + ((z + .03) / .17) ** 2)) * (y > .41)
            sag = .005 * noise.noise(V((x * 4 + s * 7, y * 3, z * 4)))
            ring.append(said(tilt @ V((x, y - sink + sag * (y > .27), z)), tone))
        rings.append(ring)
    b = bmesh.new()
    vs = [[b.verts.new(q) for q in ring] for ring in rings]
    n_ = len(vs[0])
    for lo, hi in zip(vs, vs[1:]):
        for i in range(n_):
            b.faces.new([lo[i], lo[(i + 1) % n_], hi[(i + 1) % n_], hi[i]])
    c = b.verts.new(said(tilt @ V((0, .4540, 0)), .98))
    for i in range(n_):
        b.faces.new([vs[-1][i], vs[-1][(i + 1) % n_], c])
    b.normal_update()
    if c.link_faces[0].normal.y < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    bo._take(b, "velvet_blue", Matrix(), colour=shade, soft_to=80)
    for k, y in ((-.002, .272), (-.003, .398)):
        ring = [tilt @ V((x, y + .005 * noise.noise(V((x * 4 + s * 7, y * 3, z * 4))), z)) for x, z in line(k)]
        n_ = next(i for i, q in enumerate(ring) if q.z < -.24)  # Not along the back, where it only shows between the channels.
        ring = [q for q in ring[n_:] + ring[:n_] if q.z > -.24]
        bo.tube(ring, .0070, "ribbon_teal", seg=6, caps=False, _smooth=True)


for s in (-1, 1):
    seat_(s)


def back_(u, v):
    """Channels, stuffed fat, all the way round from arm to arm: up the front, over the top and down behind."""
    s_ = u * runs[-1]
    c = on_way(s_)
    d_ = (on_way(s_ + .05) - on_way(s_ - .05)).normalized()
    out = V((-d_.y, 0, d_.x))
    t = (u - .5) * 2
    tall = .84 - .20 * abs(t) ** 2.2
    fat = abs(math.sin(u * rolls * math.pi)) ** .55
    r_ = .050 + .042 * fat
    if v < .40:
        k = v / .40
        d, y = -r_ - .014 * math.sin(k * math.pi) * fat, .22 + (tall - .09 - .22) * k
    elif v < .78:
        b_ = (v - .40) / .38 * math.pi
        d, y = -r_ * math.cos(b_), tall - .09 + (.066 + .024 * fat) * math.sin(b_)
    else:
        d, y = r_ * (1 - .12 * (v - .78) / .22), tall - .09 - (tall - .09 - .10) * (v - .78) / .22
    at = V((c.x, y, c.y)) + out * (d + .06 * (y - .22))
    return said(at, .34 + .70 * fat ** .8 * (.55 + .45 * min(1, y / .5)))


vs_ = [0, .13, .26, .40] + [.40 + .38 * k / 10 for k in range(1, 11)] + [.89, 1]
PER = (0, .07, .20, .36, .5, .64, .80, .93)  # where across each channel: close by the seams, where it turns
us_ = [(k + q_) / rolls for k in range(rolls) for q_ in PER] + [1]
# u = 0 and 1 are seams, where it is thin, and the ends of the arms are not: so they stop where the first is half full.
us_ = [max(.030, min(.970, q_)) for q_ in us_]
us_ = sorted(set(us_))
bo.sheet(lambda u, v: back_(us_[round(u * (len(us_) - 1))], vs_[round(v * (len(vs_) - 1))]), len(us_) - 1, len(vs_) - 1, "velvet_blue", colour=shade, soft_to=75)
for u in (us_[0], us_[-1]):  # Each arm ends in a padded face with a cord round it.
    rim = [back_(u, v) for v in vs_]
    low_ = [rim[-1].lerp(V((rim[0].x, rim[-1].y, rim[0].z)), k) for k in (.33, .67, 1)]
    rim = rim + low_
    mid_ = V((sum(q_.x for q_ in rim) / len(rim), sum(q_.y for q_ in rim) / len(rim), rim[0].z))
    out = V((0, 0, 1))

    def lift_(q_, k):
        """Drawn in evenly from the edge, by so much."""
        near_ = V((mid_.x, max(rim[-1].y + .07, min(rim[0].y + .30, q_.y)), q_.z))
        away = near_ - q_
        return q_ + away * min(.98, k / max(.02, away.length))
    b = bmesh.new()
    rows = [[b.verts.new(said(lift_(q_, k) + out * z_, tone)) for q_ in rim] for k, z_, tone in ((0, -.012, .7), (.004, .012, .80), (.022, .030, .96), (.050, .038, 1.0))]
    for lo, hi in zip(rows, rows[1:]):
        for i in range(len(rim)):
            j = (i + 1) % len(rim)
            b.faces.new([lo[i], lo[j], hi[j], hi[i]])
    b.faces.new(rows[-1])
    b.normal_update()
    if sum(f_.normal.z * f_.calc_area() for f_ in b.faces) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    bo._take(b, "velvet_blue", Matrix(), colour=shade, soft_to=70)
    bo.tube([q_ + out * .008 - (lift_(q_, .004) - q_) for q_ in rim + rim[:1]], .0070, "ribbon_teal", seg=6, caps=False, _smooth=True)


def pillow(p, at, size, mat, rot, n=14, seed=1):
    """Feathers in a cover: full in the middle, thin at the ears, a cord round the seam, and a dent from somebody's fist."""
    m = place(at, rot)


    def rim(a, b_):
        """Drawn in between the ears, and no ear can be turned out to a point."""
        blunt = 1 - .085 * abs(a * b_) ** 7
        return a * size / 2 * (1 - .065 * (1 - b_ * b_) * abs(a) ** 4) * blunt, b_ * size / 2 * (1 - .065 * (1 - a * a) * abs(b_) ** 4) * blunt
    for k in (1, -1):
        tone = {}

        def face(u, v, k=k, tone=tone):
            a, b_ = (-math.cos(math.pi * (1 - u if k > 0 else u))), -math.cos(math.pi * v)
            fat = max(0, (1 - a * a) * (1 - b_ * b_)) ** .42
            fold = .020 * noise.noise(V((a * 1.6 + seed * 5, b_ * 1.6, k * 3))) - .030 * math.exp(-((a - .12) ** 2 * 3 + (b_ - .75) ** 2 * 4)) * (k > 0)
            # Gathers that run in from the ears.
            ear = max(0, abs(a * b_) - .18) * .009 * math.sin(math.atan2(abs(b_), abs(a)) * 14)
            x, y = rim(a, b_)
            y -= .07 * size * math.exp(-((a - .12) / .42) ** 2) * max(0, b_) ** 2  # Somebody has hit it on the top edge,
            limp = .035 * (y / size) ** 2 + .05 * (x / size) ** 2 * (1 + y / size)  # and it leans on what is behind it.
            q_ = m @ V((x, y, k * max(0, size * .215 * fat * (1 - .20 * b_) + (fold + ear) * min(1, fat * 1.6)) - limp))
            tone[tuple(round(c, 3) for c in q_)] = .70 + .30 * min(1, fat * 1.5)
            return q_
        p.sheet(face, n, n, mat, soft_to=80, colour=lambda co, tone=tone: (tone.get(tuple(round(c, 3) for c in co), .85),) * 3)
    side_ = [-math.cos(math.pi * i / n) for i in range(n)]  # as the faces are cut
    line = [(-1, q_) for q_ in side_] + [(q_, 1) for q_ in side_] + [(1, -q_) for q_ in side_] + [(-q_, -1) for q_ in side_]
    ring = []
    for a, b_ in line:
        x, y = rim(a, b_)
        y -= .07 * size * math.exp(-((a - .12) / .42) ** 2) * max(0, b_) ** 2
        ring.append(m @ V((x, y, -(.035 * (y / size) ** 2 + .05 * (x / size) ** 2 * (1 + y / size)))))
    p.tube(ring + ring[:1], .0052, mat, seg=5, caps=False, _smooth=True)


for s, mt in ((-1, "ribbon_teal"), (1, "tie")):
    pillow(bo, (s * .690, .630, -.060), .40, mt, (-20, s * -52, s * 6), seed=2 + s)  # In the corners, out of the way of whoever sits.
for x in (-.42, .42):
    p = place(BA, (0, BY, 0)) @ V((x, .46, .02))
    r.spot("seat", tuple(p), (0, BY, 0), name="booth")

# Notes, which hang about in the air.
for i in range(13):
    x, y, z = (-1) ** i * rng.uniform(3.8, 6.4), rng.uniform(2.9, 5.6), rng.uniform(2.6, 7.6)
    if math.dist((x, z), (LS[0], LS[2])) < 2.1:
        y = min(y, 3.6)
    N_ = r.part("floating_note", (x, y, z), (0, rng.uniform(-40, 40), 0), floats=True, idle=dict(bob=[.05, .16, .05], rock=[0, 14, 7], period=rng.uniform(4, 8), offset=rng.random()), flash=dict(colour="#ffffff", power=1.0, fade=1.4, sounds=[f"key_{i % 6}"], volume=.5, burst="notes", count=3), lm=0)
    mt = "neon_teal" if i % 3 else "neon_pink"
    heads = [(0, 0), (-.30, -.03)] if i % 2 else [(0, 0)]
    for hx, hy in heads:
        N_.lathe([(0, -.0345), (.054, -.0215), (.075, 0), (.054, .0215), (0, .0345)], (hx, hy, 0), mt, 18, turn(N_, place((0, 0, 0), (0, 0, 20)), (90, 0, 0)), scale=(1.22, 1, .84), caps=False)
        N_.curve([(hx - .074, hy + .012, 0), (hx - .078, hy + .20, 0), (hx - .080, hy + .385, 0)], [.0105, .0085, .0085], mt, seg=7, steps=1)
    if i % 2:
        a, b_ = V((-.072, .392, 0)), V((-.388, .362, 0))
        strip(N_, [[tuple(c + V((0, sy * .030, sz * .012))) for sy, sz in ((-1, -.8), (0, -1.1), (1, -.8), (1, .8), (0, 1.1), (-1, .8))] for c in (a, a.lerp(b_, .33) + V((0, .004, 0)), a.lerp(b_, .67) + V((0, .004, 0)), b_)], mt, caps=True)
    else:
        rows = []
        for k in range(9):
            t = k / 8
            c = V((-.080 - .125 * math.sin(t * 2.1), .372 - .055 * t - .175 * t * t, 0))
            w_ = .038 * (1 - t) ** .8 + .003
            rows.append([tuple(c + V((0, w_ * math.cos(a), .0095 * (1 - .6 * t) * math.sin(a)))) for a in [2 * math.pi * j / 8 for j in range(8)]])
        strip(N_, rows, mt, caps=True)

# A catwalk, for whoever sees to the lamps: up the side wall by a stair, along to the stage, and out over the end of it.
# Everything is measured along the wall, up, and out from it.
own = random.Random(108)
CX_, CZ_ = plan[1]
CYAW = along(plan[1], plan[2], 0)[2]
cm_, cq = frame((CX_, 0, CZ_), (0, CYAW, 0))
DK, S0, S1, S2, S3 = 3.30, .35, 3.85, 6.72, 7.66  # how high; the stair's foot and head; where the end piece turns off, and the end
O0, O1, O2 = .14, 1.06, 2.55  # the wall's side, the hall's side, and how far out the end piece goes
r.mat("tread", "#4a5660", tex="rust", tile=.9, metal=.6, gloss=.4, relief=.8)


def bar(p, a, b_, w, t, mat, **kw):
    """A length of box section from a to b_, w across it on the level and t deep, both to its middle."""
    a, b_ = V(a), V(b_)
    d = (b_ - a).normalized()
    x = V((0, 1, 0)).cross(d)
    x = x.normalized() if x.length > 1e-3 else V((1, 0, 0))
    y = d.cross(x)
    p.mesh([cq(*(c + x * (sx * w / 2) + y * (sy * t / 2))) for c in (a, b_) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
           [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat, **kw)


dk = r.part("balcony", lm=.7)
rot_ = (0, CYAW, 0)
for s0, s1, o0, o1, n_ in ((S1, S3, O0, O1, 4), (S2, S3, O1, O2, 0)):
    if n_:
        for k in range(n_):
            a, b_ = s0 + (s1 - s0) * k / n_, s0 + (s1 - s0) * (k + 1) / n_
            dk.box((b_ - a - .006, .026, o1 - o0 - .050), cq((a + b_) / 2, DK - .013, (o0 + o1) / 2 - .012), "tread", rot_, bevel=.003)
            for j in range(6):
                dk.box((.022, .003, o1 - o0 - .16), cq(a + (b_ - a) * (j + .5) / 6, DK + .0015, (o0 + o1) / 2 - .012), "rubber", rot_, bevel=0)
    else:
        for k in range(2):
            a, b_ = o0 + (o1 - o0) * k / 2, o0 + (o1 - o0) * (k + 1) / 2
            dk.box((s1 - s0 - .050, .026, b_ - a - .006), cq((s0 + s1) / 2, DK - .013, (a + b_) / 2 - (.012 if k == 0 else .010)), "tread", rot_, bevel=.003)
            for j in range(5):
                dk.box((s1 - s0 - .16, .003, .022), cq((s0 + s1) / 2, DK + .0015, a + (b_ - a) * (j + .5) / 5), "rubber", rot_, bevel=0)
# Its frame: a channel down each edge with a toe board on it, and joists.
EDGE = [((S1, O1), (S2, O1)), ((S2, O1), (S2, O2)), ((S2, O2), (S3, O2)), ((S3, O2), (S3, O0))]
TOE = [((S1, O1 - .027), (S2 + .027, O1 - .027)), ((S2 + .027, O1 - .027), (S2 + .027, O2 - .027)), ((S2 + .027, O2 - .027), (S3 - .027, O2 - .027)), ((S3 - .027, O2 - .027), (S3 - .027, O0))]
for k, ((a, oa), (b_, ob)) in enumerate(EDGE + [((S1, O0), (S3, O0))]):
    thin = .0032 * (k % 2)  # so that no two of them have a top in the same place where they meet
    bar(dk, (a, DK - .095, oa), (b_, DK - .095, ob), .040, .15 - thin, "stage_black")
    if oa != O0 or ob != O0:
        (ta, toa), (tb_, tob) = TOE[k]  # inside of the posts, so that they stand clear of it
        bar(dk, (ta, DK + .040, toa), (tb_, DK + .040, tob), .010, .13 - thin, "stage_black")
        # Lit along underneath, like the lip of the stage.
        bar(dk, (a, DK - .182, oa), (b_, DK - .182, ob), .018, .018, "neon_teal")
# The two that carry it come out of the wall in the gaps between the panels, and have a knee under them.
KNEES = (4.692, 6.508)
for s in (S1 + .02, KNEES[0], 5.60, KNEES[1], 7.10, S3 - .02):
    bar(dk, (s, DK - .08, .012 if s in KNEES else O0), (s, DK - .08, O1), .045, .09, "truss")
bar(dk, ((S2 + S3) / 2, DK - .08, O1), ((S2 + S3) / 2, DK - .08, O2), .045, .09, "truss")
# Knees to the wall, and steels to the roof.
for s in KNEES:
    dk.box((.095, 1.05, .012), cq(s, DK - .56, .008), "truss", rot_, bevel=.002)
    bar(dk, (s, DK - .95, .016), (s, DK - .140, O1 - .170), .045, .045, "truss")
    # A cheek at each end of the knee, bolted through.
    for y, o, tri in ((DK - .125, O1 - .19, [(-.13, 0), (.11, 0), (.11, -.030), (-.10, -.140)]), (DK - .93, .014, [(0, -.07), (.15, .06), (.10, .15), (0, .15)])):
        gm = cm_ @ place((s, y, o), (0, -90, 0))
        for e in (-.0265, .0225):
            dk.plate(tri, .004, tuple(gm @ V((0, 0, e))), "truss", turn(dk, gm))
        c = sum((V(q_) for q_ in tri), V((0, 0))) / 4
        for e in (-1, 1):
            bolt(dk, tuple(gm @ V((c.x, c.y, e * .0265))), turn(dk, gm, (90 * e, 0, 0)), 1.3)
    for y in (DK - 1.05, DK - .60, DK - .16):
        for e in (-.034, .034):
            bolt(dk, cq(s + e, y, .014), (90, CYAW, 0), 1.3)
for s, o in ((S1 + .30, O1 + .034), (S2 - .30, O1 + .034), (S2 + .12, O2 + .034), (S3 - .12, O2 + .034)):
    foot = V(cq(s, DK - .09, o))
    up_ = h(foot.x, foot.z)
    dk.box((.07, .11, .026), tuple(foot + V((0, .0, 0))), "truss", rot_, bevel=.003)
    dk.tube([foot + V((0, .05, 0)), V((foot.x, up_ - .05, foot.z))], .0075, "chrome", seg=6)
    dk.lathe([(.0060, -.070), (.0180, -.060), (.0180, -.030), (.0650, -.020), (.0680, .006)], (foot.x, up_, foot.z), "truss", 12, caps=False)
    dk.lathe([(.0060, 0), (.016, .006), (.016, .15), (.0060, .156)], tuple(foot + V((0, 1.32, 0))), "chrome", 8, caps=False)

rs = r.part("catwalk_rails")
for (a, oa), (b_, ob) in EDGE:
    ln = math.hypot(b_ - a, ob - oa)
    n_ = max(1, round(ln / .98))
    for k in range(1 if (a, oa) != EDGE[0][0] else 0, n_ + 1):  # one at each corner, and it is both sides' own
        s, o = a + (b_ - a) * k / n_, oa + (ob - oa) * k / n_
        if o < O0 + .05:
            o = O0 + .02
        rs.tube([cq(s, DK - .03, o), cq(s, DK + 1.06, o)], .019, "truss", seg=10, caps=False)
        rs.lathe([(.034, -.022), (.034, -.012), (.0195, -.004)], cq(s, DK, o), "truss", 10, caps=False)
        rs.lathe([(.0195, -.030), (.0255, -.024), (.0265, 0)], cq(s, DK + 1.052, o), "truss", 10, caps=False)
line = [(S1, O1), (S2, O1), (S2, O2), (S3, O2), (S3, O0 + .0)]
for y, rad, seg in ((1.07, .024, 10), (.60, .015, 6)):
    rs.tube([cq(s, DK + y, o) for s, o in line], rad, "truss", seg=seg)
rs.tube([cq(s, DK + 1.07, o) for s, o in ((S2, O1 + .30), (S2, O2 - .12))], .0275, "rubber", seg=10)

# The stair: fifteen rises of 22 cm, on two flat strings.
sr = r.part("steps", lm=.7)
RISES = 15
go_, up1 = (S1 - S0) / RISES, DK / RISES
W0, W1 = O0 + .02, O0 + .80
# Channel, its back to the treads and its flanges out, on a foot that is bolted to the floor.
sd, cd_ = V((S1 - S0, DK)).normalized(), V((-DK, S1 - S0)).normalized()
for o, way_ in ((W0, -1), (W1, 1)):
    bar(sr, (S0 - .02, -.085, o), (S1 + .015, DK - .105, o), .012, .225, "stage_black")
    for e in (-1, 1):
        off_ = cd_ * (e * .109)
        bar(sr, (S0 - .02 + off_.x - sd.x * .1, -.085 + off_.y - sd.y * .1, o + way_ * .030), (S1 + .015 + (off_.x if e > 0 else 0), DK - .105 + (off_.y if e > 0 else -.109 / cd_.y), o + way_ * .030), .050, .012, "stage_black")
    sr.box((.36, .010, .13), cq(S0 + .035, .005, o + way_ * .030), "stage_black", rot_, bevel=.002)
    for e in (-.155, .155):
        bolt(sr, cq(S0 + .035 + e, .010, o + way_ * .040), (0, CYAW, 0), 1.4)
for k in range(1, RISES):
    s = S0 + go_ * (k + .5) - .02
    sr.box((go_ + .035, .028, W1 - W0 - .022), cq(s, up1 * k - .014, (W0 + W1) / 2), "tread", rot_, bevel=.003)
    sr.box((.024, .003, W1 - W0 - .06), cq(s - go_ / 2 + .012, up1 * k + .0015, (W0 + W1) / 2), "rubber", rot_, bevel=0)
    for e in (-.07, .07):  # what holds it to the string
        bolt(sr, cq(s + e, up1 * k - .040 + e * .25, W1 + .006), (90, CYAW, 0), 1.0)
    sr.box((.010, .012, W1 - W0 - .05), cq(s - go_ / 2 - .008, up1 * k - .036, (W0 + W1) / 2), "neon_pink" if k % 2 else "neon_teal", rot_, bevel=0)
slope = lambda t_, y, o: cq(S0 + (S1 - S0) * t_, DK * t_ + y, o)
TILT_ = math.degrees(math.atan2(DK, S1 - S0))
for t_ in (.045, .355, .665, .975):  # Posts, each on a shoe on the flange.
    sr.tube([slope(t_, .055, W1 + .022), slope(t_, .975, W1 + .022)], .017, "truss", seg=10, caps=False)
    sr.box((.090, .010, .046), slope(t_, .064, W1 + .026), "truss", (0, CYAW, TILT_), bevel=.002)
    for e in (-.032, .032):
        sr.lathe([(.007, 0), (.0065, .005), (0, .0055)], tuple(V(slope(t_, .070, W1 + .026)) + (V(cq(sd.x, sd.y, 0)) - V(cq(0, 0, 0))) * e), "chrome", 6, turn(sr, Matrix(), (0, CYAW, TILT_)), caps=False)
# The rail turns over at the foot and comes back as the lower one, in one piece, as those on the floor do.
RO = W1 + .022
loop = [cq(S1, DK + 1.07, O1), slope(.985, 1.000, RO), slope(.90, .985, RO), slope(.05, .985, RO), slope(-.030, .975, RO), slope(-.075, .90, RO), slope(-.080, .76, RO), slope(-.045, .605, RO), slope(.02, .515, RO), slope(.10, .50, RO), slope(.90, .50, RO), slope(.985, .515, RO), cq(S1, DK + .60, O1)]
sr.tube(eased(loop, .0035), .019, "truss", seg=10, _smooth=True, caps=False)
# And one along the wall, that goes home to it at both ends.
sr.tube(eased([slope(-.03, .92, .0), slope(-.03, .92, .060), slope(-.012, .92, .085), slope(.05, .92, .085), slope(.92, .92, .085), slope(.965, .92, .085), slope(.983, .92, .060), slope(.983, .92, .0)], .002), .017, "truss", seg=10, _smooth=True, caps=False)
for t_ in (-.03, .983):
    sr.lathe([(.036, 0), (.036, .006), (.018, .010)], slope(t_, .92, .001), "truss", 12, (90, CYAW, 0), caps=False)
for t_ in (.08, .5, .9):
    sr.tube([slope(t_, .90, .085), slope(t_, .84, .06), slope(t_, .84, .0)], .008, "truss", seg=5, caps=False)
bar(sr, (S1, DK - .096, O0 + .021), (S1, DK - .096, O1 - .021), .040, .145, "stage_black")

# What feet and hands find.
r.collider((S3 - S1 + .05, .16, O1 - O0 + .12), cq((S1 + S3) / 2 - .02, DK - .08, (O0 + O1) / 2 - .06), rot_)
r.collider((S3 - S2, .16, O2 - O1), cq((S2 + S3) / 2, DK - .08, (O1 + O2) / 2), rot_)
tilt_ = math.degrees(math.atan2(DK, S1 - S0))
long_ = math.hypot(DK, S1 - S0)
nx_, ny_ = -math.sin(math.radians(tilt_)), math.cos(math.radians(tilt_))
r.collider((long_ + .06, .14, W1 + .02), cq((S0 + S1) / 2 - nx_ * .07, DK / 2 - ny_ * .07, W1 / 2 + .01), (0, CYAW, tilt_))
r.collider((long_, 1.0, .05), cq((S0 + S1) / 2 + nx_ * .42, DK / 2 + ny_ * .42, W1 + .02), (0, CYAW, tilt_))
for (a, oa), (b_, ob) in EDGE:
    r.collider((abs(b_ - a) + .05, 1.15, abs(ob - oa) + .05), cq((a + b_) / 2, DK + .575, (oa + ob) / 2), rot_)
r.collider((.05, 1.15, O1 - W1), cq(S1, DK + .575, (O1 + W1) / 2), rot_)


def can(p, m, lens, k=1.0):
    """A parcan, hung by its yoke from the middle of m, whose z is where it looks, if it looks level."""
    at = lambda x, y, z: tuple(m @ V((x * k, y * k, z * k)))
    p.lathe([(0, -.17), (.060, -.158), (.098, -.075), (.102, .115), (.110, .117), (.110, .128), (.098, .128), (.095, .035)], at(0, 0, 0), "housing", 22, turn(p, m, (90, 0, 0)), caps=False, scale=k)
    p.lathe([(.0955, .040), (.060, .054), (0, .060)], at(0, 0, 0), lens, 22, turn(p, m, (90, 0, 0)), caps=False, scale=k)
    for s in (-1, 1):
        p.lathe([(.020, 0), (.020, .022), (.012, .026)], at(s * .100, 0, 0), "chrome", 8, turn(p, m, (0, 0, -90 * s)), caps=False, scale=k)


def flaps(p, m, k=1.0):
    """Four doors round the mouth of a can, each open as far as somebody left it."""
    for a, open_ in ((0, 24), (90, 40), (180, 12), (270, 36)):
        fm = m @ place((0, 0, .132 * k), (0, 0, a)) @ place((0, .104 * k, 0), (90 - open_, 0, 0))
        p.plate([(-.088 * k, 0), (.088 * k, 0), (.060 * k, .105 * k), (-.060 * k, .105 * k)], .003, tuple(fm.translation), "housing", turn(p, fm))


def hung(name, s, o, aim_, lens, colour):
    """One of them, on a clamp under the edge at s, o."""
    at = V(cq(s, DK - .52, o))
    d = V(aim_) - at
    yaw, pit = math.degrees(math.atan2(d.x, d.z)), math.degrees(math.atan2(-d.y, math.hypot(d.x, d.z)))
    way = d.normalized()
    p = r.part(name, tuple(at), lamp=dict(bulb=lens, light=dict(colour=colour, power=5, reach=7, at=list(way * .45), bulb=.1)), loose=True)
    can(p, place((0, 0, 0), (pit, yaw, 0)), lens)
    flaps(p, place((0, 0, 0), (pit, yaw, 0)))
    ym = place((0, 0, 0), (0, yaw, 0))
    p.tube([tuple(ym @ V(q)) for q in ((-.122, 0, 0), (-.122, .15, 0), (-.10, .19, 0), (.10, .19, 0), (.122, .15, 0), (.122, 0, 0))], .008, "housing", seg=5)
    p.lathe([(.008, .18), (.008, .315)], (0, 0, 0), "chrome", 6, caps=False)
    p.box((.05, .035, .07), (0, .328, 0), "housing", (0, CYAW, 0), bevel=0)


hung("catwalk_lamp", S2 - .75, O1, (3.2, .9, 9.4), "neon_pink", "#ff86bd")
hung("catwalk_lamp", S2 + .47, O2, (0, 1.0, 10.6), "neon_teal", "#7df5ea")
# The big one, which follows whoever is singing. Somebody has left it on the microphone.
at = V(cq(S2 + .30, DK + 1.42, O2 - .34))
d = V((0, SH + 1.2, 10.0)) - at
yaw, pit = math.degrees(math.atan2(d.x, d.z)), math.degrees(math.atan2(-d.y, math.hypot(d.x, d.z)))
fs = r.part("follow_spot", tuple(at), lamp=dict(bulb="neon_teal", light=dict(colour="#d8fffb", power=6, reach=8, at=list(d.normalized() * .7), bulb=.1)), loose=True)
fm_ = place((0, 0, 0), (pit, yaw, 0))
# A lamp house with louvres, a gate with its levers, a long barrel in two sizes, and a box of colours on the end.
fr = lambda d=(0, 0, 0): turn(fs, fm_, d)
fq = lambda x, y, z: tuple(fm_ @ V((x, y, z)))
fs.box((.250, .250, .330), fq(0, 0, -.150), "housing", fr(), bevel=.022, segments=2)
fs.box((.200, .016, .250), fq(0, .131, -.150), "housing", fr(), bevel=.005)
for k in range(5):
    fs.box((.150, .003, .014), fq(0, .1395, -.240 + k * .045), "rubber", fr(), bevel=0)
    for s in (-1, 1):
        fs.box((.006, .010, .190), fq(s * .1275, -.070 + k * .034, -.185), "rubber", fr((0, 0, 24 * s)), bevel=0)
fs.box((.180, .150, .004), fq(0, -.010, -.3165), "edging", fr(), bevel=.0015)
for x, y in ((-.080, -.075), (.080, -.075), (.080, .055), (-.080, .055)):
    bolt(fs, fq(x, y, -.3185), fr((-90, 0, 0)), .9)
fs.lathe([(.108, .010), (.108, .070), (.100, .076), (.092, .078), (.092, .235), (.098, .238), (.098, .258), (.084, .262), (.084, .470), (.092, .474), (.092, .500), (.082, .502), (.078, .440)], (0, 0, 0), "housing", 26, fr((90, 0, 0)), caps=False)
fs.lathe([(.0785, .446), (.050, .462), (0, .468)], (0, 0, 0), "neon_teal", 26, fr((90, 0, 0)), caps=False)
fs.box((.230, .250, .040), fq(0, .012, .345), "housing", fr(), bevel=.006)
for k in range(6):  # A lever to each colour. One is down.
    y0, y1 = (.137, .172) if k != 2 else (.130, .150)
    fs.tube([fq(-.085 + k * .034, y0, .345), fq(-.085 + k * .034, y1, .345 if k != 2 else .392)], .0032, "chrome", seg=5, caps=False)
    fs.ball(.0075, fq(-.085 + k * .034, y1, .345 if k != 2 else .392), ("tie", "shell_teal", "key_white")[k % 3], seg=8)
for z, a in ((.112, 18), (.160, -24)):  # The iris, and the blades that square it off.
    e = V((math.sin(math.radians(a)), math.cos(math.radians(a)), 0))
    fs.tube([fq(*(e * .088 + V((0, 0, z)))), fq(*(e * .128 + V((0, 0, z))))], .0040, "chrome", seg=6, caps=False)
    fs.lathe([(.0095, 0), (.0110, .006), (.0095, .020), (0, .022)], fq(*(e * .124 + V((0, 0, z)))), "rubber", 10, _facing(fm_, e), caps=False)
ym = place((0, 0, 0), (0, yaw, 0))
# The fork, bent out of flat bar, and a wheel to nip it up on each side.
bow_ = [(-.158, .035), (-.158, -.180), (-.128, -.214), (.128, -.214), (.158, -.180), (.158, .035)]
strip(fs, [[tuple(ym @ V((x * k, y * k_, z))) for k, k_, z in ((1, 1, -.022), (1, 1, .022), (.958, .972, .022), (.958, .972, -.022))] for x, y in bow_], "housing", caps=True, smooth=False)
for s in (-1, 1):
    fs.lathe([(.030, .000), (.034, .004), (.034, .016), (.026, .022), (0, .023)], tuple(ym @ V((s * .158, 0, 0))), "rubber", 14, turn(fs, ym, (0, 0, -90 * s)), caps=False)
    fs.lathe([(.020, -.034), (.020, .002)], tuple(ym @ V((s * .158, 0, 0))), "chrome", 10, turn(fs, ym, (0, 0, -90 * s)), caps=False)
fs.tube([(0, -.205, 0), (0, -1.10, 0)], .021, "housing", seg=12)
fs.lathe([(.020, -.55), (.034, -.54), (.034, -.46), (.020, -.45)], (0, 0, 0), "chrome", 10, caps=False)
for k in range(3):
    a = math.radians(yaw + 60 + 120 * k)
    fs.tube([(0, -.98, 0), (math.sin(a) * .27, -1.402, math.cos(a) * .27)], .012, "housing", seg=6)
    fs.ball(.018, (math.sin(a) * .27, -1.402, math.cos(a) * .27), "rubber", seg=6)
for s in (-1, 1):  # Handles, to steer it by.
    fs.tube(eased([fq(s * .085, .085, -.300), fq(s * .085, .085, -.345), fq(s * .085, .070, -.372), fq(s * .085, -.020, -.380), fq(s * .085, -.075, -.372), fq(s * .085, -.090, -.345), fq(s * .085, -.090, -.300)], .002), .0095, "rubber", seg=8, _smooth=True, caps=False)
rope(rs, [cq(S2 + .30, DK + .010, O2 - .34), cq(S2 + .42, DK + .010, O2 - .70), cq(S2 + .30, DK + .010, O1 + .35), cq(S2 + .72, DK + .010, O1 - .1), cq(S2 - .6, DK + .010, O0 + .12), cq(S1 + .4, DK + .010, O0 + .08), cq(S1 + .1, DK + .010, O0 + .05)], .006, steps=3, seg=4)
# Spare lead, coiled and strapped to the rail by its top, the loops hanging as they please.
own = random.Random(41)
CS, CY = S2 - 1.35, DK + 1.07
turns_ = []
for j in range(5 * 9 + 1):
    a, k = math.pi / 2 + 2 * math.pi * j / 9, j / 9
    low = .5 - .5 * math.sin(a)  # 0 at the strap, 1 at the foot
    turns_.append(cq(CS + math.cos(a) * (.118 + .010 * math.sin(k * 2.3)) * (1 - .25 * low) + .016 * math.sin(k * 1.7) * low, CY + .002 - .330 * low - .022 * math.sin(k * 2.9 + 1) * low - .006 * (k % 2), O1 + .034 + .011 * math.sin(k * 2.2) * (.5 + low) + .006 * low))
turns_ += [cq(CS + .07, CY - .20, O1 + .047), cq(CS + .078, CY - .40, O1 + .044), cq(CS + .070, CY - .47, O1 + .040)]
rs.tube(eased(turns_, .004), .0055, "cable", seg=4, _smooth=True)
rs.lathe([(.0045, 0), (.0068, .004), (.0068, .038), (.0090, .040), (.0090, .056), (0, .057)], cq(CS + .070, CY - .525, O1 + .040), "chrome", 9, caps=False)
strap = [(.0 + .0275 * math.cos(a), .0275 * math.sin(a)) for a in [math.radians(75 + 30 * i) for i in range(8)]] + [(.048, -.016), (.050, .006), (.036, .022)]
strip(rs, [[cq(CS + sx * .013, CY + y * k, O1 + o * k) for sx, k in ((-1, 1), (1, 1), (1, 1.08), (-1, 1.08))] for o, y in strap + strap[:1]], "tape_pink", smooth=False)

# Light for the floor: a hoop over the crowd, and a pink tube over the way in.
hr_ = r.part("house_ring")
HR = (.35, 5.75, 4.1)
hr_.lathe([(.690, -.032), (.750, -.032), (.757, 0), (.748, .036), (.692, .036), (.683, 0), (.690, -.032)], HR, "housing", 40, caps=False)
hr_.lathe([(.706, -.0315), (.712, -.0450), (.728, -.0450), (.734, -.0315)], HR, "neon_teal", 40, (0, 0, 0), caps=False)
top_ = V((HR[0], h(HR[0], HR[2]), HR[2]))
for k in range(3):
    a = 2 * math.pi * k / 3 + .4
    e = V((HR[0] + .720 * math.cos(a), HR[1] + .036, HR[2] + .720 * math.sin(a)))
    hr_.lathe([(.013, -.004), (.013, .012), (.005, .022)], tuple(e), "chrome", 12, caps=False)
    hr_.tube([e + V((0, .012, 0)), top_ + V((0, -.030, 0))], .0030, "chrome", seg=6)
hr_.lathe([(.020, -.062), (.055, -.056), (.075, -.036), (.078, .010)], tuple(top_), "housing", 24)
rope(hr_, [(HR[0] + .705, HR[1] + .036, HR[2]), (HR[0] + .60, HR[1] + .20, HR[2] + .01), (HR[0] + .25, HR[1] + .95, HR[2] + .02), (HR[0] + .03, top_.y - .05, HR[2] + .01)], .0045)
ov = r.part("over_door")
OY = 3.62
ov.tube([(-.86, OY, .175), (.86, OY, .175)], .0130, "neon_pink", seg=14)
for s in (-1, 1):
    ov.lathe([(.0190, 0), (.0190, .055), (.0140, .062)], (s * .925, OY, .175), "housing", 14, (0, 0, 90 * s))
    ov.lathe([(.040, -.180), (.042, -.160), (.012, -.150), (.010, -.010)], (s * .895, OY, .175), "housing", 14, (90, 0, 0))
r.light((HR[0], 5.45, HR[2]), "#a8e4f0", 17, 13, bulb=.6)
r.light((0, 3.45, .45), "#ffb0d0", 6, 8, bulb=.1)
r.light((0, 4, 13.0), "#4ff0e2", 5, 8, bulb=.6)

# The mat is a rag rug: strips of whatever was left over, beaten up close, with their warp knotted at both ends.
hm_ = f.home_mat(r, (0, .005, 1.3), 0, "tape_teal", "tape_pink")
bmesh.ops.delete(hm_.bm, geom=hm_.bm.verts[:], context="VERTS")
own = random.Random(1939)
hm_.box((.93, .0045, .575), (0, .0028, 0), "baffle", bevel=0, colour="#0f3f42")
RAGS = ("#17605f", "#1d7d78", "#125052", "#24908a", "#1a6a6c")
for k in range(19):
    z = -.279 + k * .031
    edge = min(k, 18 - k)
    dye = rgb("#8e2a5b" if edge < 2 else "#b8c9c2" if edge == 3 else RAGS[own.randrange(5)])
    rows, tone = [], {}
    for j in range(10):
        x, fat = -.462 + j * .924 / 9 + own.uniform(-.008, .008) * (0 < j < 9), own.uniform(.86, 1.06)
        shift = .0022 * math.sin(j * 1.7 + k * 2.3)
        ring = [(x, .0030, z - .0172 * fat + shift), (x, .0095 * fat, z - .0105 + shift), (x, .0112 * fat, z + shift), (x, .0095 * fat, z + .0105 + shift), (x, .0030, z + .0172 * fat + shift)]
        if k in (0, 18):  # down to the floor on the outside
            n__ = 0 if k == 0 else 4
            ring[n__] = (x, -.0045, ring[n__][2])
        if j in (0, 9):  # tucked under
            ring = [(x, min(y, .0046), z_) for x, y, z_ in ring]
        rows.append(ring)
        shade_ = own.uniform(.66, 1)
        for n__, q_ in enumerate(ring):
            tone[tuple(round(c, 4) for c in q_)] = shade_ * (.45, .85, 1, .85, .45)[n__]
    hm_.sheet(lambda u, v, rows=rows: rows[round(u * 9)][round(v * 4)], 9, 4, "baffle", soft_to=80, uv_scale=(1.9, .07), uv_at=(own.random(), own.random()),
              colour=lambda co, tone=tone, dye=dye: tuple(c * tone.get(tuple(round(q_, 4) for q_ in co), .8) for c in dye))
for s in (-1, 1):
    for k in range(16):
        z = -.265 + k * .0353
        a = own.uniform(-.010, .010)
        hm_.tube([(s * .458, .0055, z), (s * .474, .0058, z + a * .3), (s * (.506 + own.uniform(-.006, .008)), .0022, z + a)], [.0030, .0036, .0031], "baffle", seg=4, colour="#cfd6c8")
hm_.slots = ["baffle"]
for f_ in hm_.bm.faces:
    f_.material_index = 0
r.spawn((0, .03, 1.3), 0)
r.spot("sound", (0, 3, 11.5), clip="loop_stage", volume=.5, reach=20, near=6)
r.spot("bits", (0, 3, 9), of="stars", size=[10, 5, 8], colour="#9ffff4", rate=10)
r.spot("probe", (0, 2.2, 7), size=[15, 7.8, 14.6], centre=[0, 1.7, 0])
r.air(ambient="#6f97a8", fog="#16323a", density=.012, bounds=((0, 3.8, 7.1), (15.6, 8, 15)))

# On the landing: leeks for the encore. Take one in.
p = r.part("porch_bucket", (-1.40, 0, -.50), porch=True, solid=True, touch=dict(sounds=["metal_0", "metal_1"], volume=.4))
p.lathe([(.122, .014), (.124, 0), (.131, 0), (.139, .080), (.1430, .086), (.1405, .094), (.171, .300), (.1750, .308), (.1725, .316), (.176, .342), (.185, .346), (.185, .354), (.177, .357), (.126, .030), (0, .028)],
        (0, 0, 0), "ribbon_teal", 32, caps=False)
p.lathe([(.1510, .167), (.1575, .168), (.1665, .232), (.1610, .234)], (0, 0, 0), "tie", 32, caps=False)
for s in (-1, 1):
    p.lathe([(.022, -.004), (.022, .004), (.010, .007), (.008, .016), (0, .017)], (s * .1745, .300, 0), "chrome", 16, (0, 0, -90 * s), caps=False)
p.curve([(.186, .300, 0), (.198, .270, .030), (.172, .190, .118), (.080, .135, .192), (0, .128, .208), (-.080, .135, .192), (-.172, .190, .118), (-.198, .270, .030), (-.186, .300, 0)], .0030, "chrome", seg=6, steps=3)
for k in range(5):
    a = k * 1.257 + .2
    z_ = .80 + .07 * (k % 3)
    leek(p, .80 + .07 * (k % 3), (math.cos(a) * (.060 + .088 * z_), .034 + .318 * z_, math.sin(a) * (.060 + .088 * z_)), (math.sin(a) * 15.5, 0, -math.cos(a) * 15.5), leaves=5, nu=4, nv=7, roots=0, seg=9)
s = r.part("porch_star", (1.38, .30, -.46), porch=True, lamp=dict(bulb="neon_teal", light=dict(colour="#5ff2e6", power=.9, reach=2.6, at=[0, 0, -.2], bulb=.08)))


def star(R, k_, rnd=.03):
    """Five points, each bent round rather than snapped."""
    c = [V((math.cos(math.radians(90 + 36 * k)), math.sin(math.radians(90 + 36 * k)), 0)) * R * (1 if k % 2 == 0 else k_) for k in range(10)]
    out = []
    for i in range(10):
        a, b_, d = c[i - 1], c[i], c[(i + 1) % 10]
        p0, p1 = b_ + (a - b_).normalized() * rnd, b_ + (d - b_).normalized() * rnd
        out += [(p0 * (1 - t) ** 2 + b_ * 2 * t * (1 - t) + p1 * t * t) for t in (0, .25, .5, .75, 1)]
    return out + out[:1]


FY = -.30
s.tube(star(.285, .46, .035), .0120, "neon_teal", seg=8, caps=False)
s.tube([q + V((0, 0, .004)) for q in star(.190, .46, .028)], .0085, "neon_pink", seg=6, caps=False)
# A flat star of sheet behind it, on a post in a round foot, with little clips to the glass.
back_ = star(.262, .47, .03)[:-1]
s.plate([(q.x, q.y) for q in back_], .012, (0, 0, .040), "housing", bevel=0)
for ln, w_ in ((star(.285, .46, .035), .012), (star(.190, .46, .028), .0085)):
    for k in range(1 if w_ < .01 else 0, 10, 2):
        a, b_ = ln[k * 5 + 4], ln[(k * 5 + 5) % 50]
        c = a.lerp(b_, .5)
        s.lathe([(.0045, 0), (.0045, .038), (.0075, .040)], (c.x, c.y, .004), "chrome", 8, (90, 0, 0), caps=False)
        s.lathe([(w_ - .0004, -.004), (w_ + .0030, 0), (w_ - .0004, .004)], (c.x, c.y, .004 if w_ < .01 else 0), "chrome", 9, _facing(Matrix(), b_ - a), caps=False)
s.lathe([(.014, .012), (.014, .300)], (0, FY, .062), "housing", 16, caps=False)
s.lathe([(.105, 0), (.110, .004), (.110, .012), (.104, .018), (.030, .024), (.015, .034)], (0, FY, .062), "housing", 32, caps=False)
rope(s, [(.02, FY + .24, .062), (.05, FY + .10, .085), (.09, FY + .012, .13), (.17, FY + .006, .17), (.20, FY + .006, .22)], .004)
r.spot("bunny", (-5.0, .02, 6.6), (0, 110, 0))

# What differs only in its colour is one material, with the colour in its points: fewer to set up for every frame.
SAME = {"gaffer": ("tape", "#1b1e22"), "tape_white": ("tape", "#d3d2c6"), "tape_teal": ("tape", "#2c9f98"), "tape_pink": ("tape", "#c4397a"), "line_paint": ("tape", "#b9a24c"),
        "shell_teal": ("lacquer", "#1fa79f"), "shell_pink": ("lacquer", "#d8246f"), "bottle_red": ("lacquer", "#8e2026"),
        "cone": ("housing", (1, 1, 1)), "cable": ("housing", (.42, .40, .36))}
for p in r.parts:
    if not any(s in SAME for s in p.slots):
        continue
    if p.col is None:
        p.col = p.bm.loops.layers.float_color.new("Col")
        for f_ in p.bm.faces:
            for l in f_.loops:
                l[p.col] = (1, 1, 1, 0)
    was = list(p.slots)
    p.slots = list(dict.fromkeys(SAME[s][0] if s in SAME else s for s in was))
    for f_ in p.bm.faces:
        name = was[f_.material_index]
        if name in SAME:
            name, tint = SAME[name]
            tint = rgb(tint)
            for l in f_.loops:
                c = l[p.col]
                l[p.col] = (c[0] * tint[0], c[1] * tint[1], c[2] * tint[2], c[3])
        f_.material_index = p.slots.index(name)
for name in SAME:
    del r.rig["materials"][name]
r.save()
