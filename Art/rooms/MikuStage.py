"""A stage with the lights up and nobody on it yet. Homage, for Ceri, to a certain teal-haired singer:
two ribbons, one leek, and the number thirty-nine."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import flora
import furniture as f
from kit import Room, mix, place
from mathutils import Vector
from shell import along, shell, window

r = Room("MikuStage", seed=39)
rng = r.random
TEAL, PINK = "#39c5bb", "#e12885"
r.mat("hall", "#33485c", tex="plaster", tile=3, gloss=.25)
r.mat("hall_floor", "#5a7084", tex="boards", tile=2.2, gloss=.6)
r.mat("stage_black", "#232b36", gloss=.75)
r.mat("tile_glass", "#10282a", gloss=.92, glow="#0d5550", power=.55)
r.mat("tile_pink", "#280d1c", gloss=.92, glow="#5e1038", power=.55)
r.mat("neon_teal", "#0d3a38", glow="#4ff0e2", power=1.0)
r.mat("neon_pink", "#3a0d22", glow="#ff4f9f", power=1.0)
r.mat("neon_white", "#4a5a5a", glow="#e8fffb", power=.95)
r.mat("ribbon_teal", "#39c5bb", gloss=.55, wrap=.7, twosided=True, glow="#0c4a46", power=.6)
r.mat("tie", "#d8246f", gloss=.5, glow="#6a0a30", power=.4)
r.mat("leek_white", "#f2f6e6", gloss=.45)
r.mat("leek_green", "#5fae4a", gloss=.45)
r.mat("truss", "#7c868c", metal=.8, gloss=.5)
r.mat("speaker", "#0d0f12", tex="cloth", tile=.4, gloss=.15)
r.mat("cone", "#23282e", gloss=.6)
r.mat("beam", shader="Beam", props={"_Color": "#4fe8dc*0.30"})
r.mat("beam_pink", shader="Beam", props={"_Color": "#ff5fa8*0.30"})

plan = [(4.4, 0), (7.6, 3.6), (7.2, 11.6), (4.0, 14.4), (-4.4, 14.1), (-7.4, 11.0), (-7.0, 3.2), (-4.0, 0)]
h = lambda x, z: 7.4 - .05 * x * x * .35 + .06 * z
shell(r, plan, h, "hall", "hall_floor", "hall", skirting="stage_black")
r.doorframe("stage_black", "neon_teal")
SZ, SH = 9.3, .85
curve_ = [(math.cos(a) * 5.2, SZ + 1.4 - math.sin(a) * 2.8) for a in [math.pi * k / 24 for k in range(25)]]
out = [(x, z) for x, z in curve_][::-1] + [(5.2, 13.3), (-5.2, 13.3)]
st = r.part("stage", solid=True)
st.prism(out, SH, (0, 0, 0), "stage_black", bevel=.02)
st.tube([(x, SH - .05, z - .03) for x, z in curve_], .028, "neon_teal", seg=6)
st.tube([(x, SH * .42, z - .02) for x, z in curve_], .014, "neon_pink", seg=6)
for k in range(4):
    st.box((1.7, SH * (k + 1) / 5, .32), (-4.35 + .04 * k, SH * (k + 1) / 10, 7.30 + .3 * k), "stage_black", (0, 4, 0), bevel=.01)
    st.box((1.6, .02, .03), (-4.35 + .04 * k, SH * (k + 1) / 5 - .01, 7.145 + .3 * k), "neon_teal", (0, 4, 0), bevel=0)
# Every tile answers a foot.
n = 0
for i in range(-4, 5):
    for j in range(5):
        x, z = i * .93, 8.55 + j * .93
        if z - .45 < SZ + 1.4 - 2.8 * math.sqrt(max(0, 1 - (min(5.1, abs(x) + .45) / 5.2) ** 2)) + .12:
            continue
        pink = (i + j) % 2 == 0
        t = r.part("tile", (x, SH + .012, z), flash=dict(colour="#ff5fae" if pink else "#6ffff0", power=1.35, fade=1.1, sounds=[f"chime_{(i + 4 + j * 2) % 6}"], volume=.28, tags=["Foot", "Hand", "Finger"], size=[.86, .3, .86], cooldown=.25), loose=True, lm=0)
        t.box((.86, .028, .86), (0, 0, 0), "tile_pink" if pink else "tile_glass", bevel=.012)
        n += 1
print("tiles", n)
# Thirty-nine. San kyuu.
bk = r.part("backdrop")
bk.text("39", 4.6, (0, 4.1, 13.72), "neon_teal", (0, 180, 0), depth=.10)
bk.text("39", 4.75, (0, 4.1, 13.80), "neon_pink", (0, 180, 0), depth=.04)
for i in range(31):
    x = -4.6 + i * .307
    hh = .35 + 1.5 * abs(math.sin(i * .9) * math.cos(i * .37)) + .4 * math.exp(-(x / 2) ** 2)
    b = r.part("level_bar", (x, SH + .02, 13.35 - .02 * abs(x)), idle=dict(bob=[0, .22 * (hh - .3), 0], period=.92 + .11 * (i % 5), offset=(i * .37) % 1), lm=0, loose=True)
    b.box((.2, hh, .06), (0, hh / 2 - .3, 0), "neon_teal" if i % 4 else "neon_pink", bevel=.015)
st.box((10, .34, .6), (0, SH + .10, 13.3), "stage_black", bevel=.03)
# Two ribbons, tied up high, falling either side of an empty place.
rb = r.part("ribbons")
for s in (-1, 1):
    top = (s * 2.1, 6.25, 11.4)
    path = lambda v, s=s: (s * (2.1 + 1.75 * math.sin(v * 1.9) + .55 * math.sin(v * 5.2)), 6.25 + .5 * math.sin(v * 3.1) - 5.2 * v ** 1.25, 11.4 + .7 * math.sin(v * 4) - .5 * v)
    for k in range(5):
        rb.sheet(lambda u, v, k=k, s=s: (lambda c, w, tw: (c[0] + math.cos(tw) * (u - .5) * w, c[1], c[2] + math.sin(tw) * (u - .5) * w))(path(v), (.24 + .62 * math.sin(math.pi * min(1, v * .85 + .08))) * (1 - .1 * k), k * .63 + 1.1 * v * s), 4, 26, "ribbon_teal", uv_scale=(1, 1))
    for y in (-.02, .12):
        rb.box((.52, .11, .52), (top[0], top[1] + y, top[2]), "tie", (12 * s, 20 + 30 * y, 14 * s), bevel=.03)
    rb.box((.36, .05, .36), (top[0], top[1] + .05, top[2]), "stage_black", (12 * s, 22, 14 * s), bevel=.02)
    rb.tube([top, (top[0], 7.3, top[2])], .008, "truss", seg=5)
# The microphone. It is on.
mic = r.part("mic", (0, SH + .03, 10.0), solid=True)
mic.lathe([(.16, 0), (.17, .015), (.02, .035), (.012, 1.28)], (0, 0, 0), "truss", 18)
mic.tube([(0, 1.27, 0), (.01, 1.36, -.09)], .011, "truss", seg=7)
mh = r.part("mic_head", (0.012, SH + 1.41, 9.89), grab=dict(name="Microphone", mass=.3, sounds=["metal_1"], home_after=25), touch=dict(sounds=["chime_4", "chime_5"], volume=.4, burst="notes", count=5))
mh.tube([(0, -.02, .07), (0, .03, -.05)], [.013, .02], "stage_black", seg=10)
mh.ball(.034, (0, .045, -.075), "truss", seg=12)
mh.lathe([(.026, 0), (.027, .008), (.026, .016)], (0, .022, -.047), "neon_teal", 14, (-66, 0, 0), caps=False)
tr = r.part("truss")
for z, w in ((8.6, 6.2), (12.6, 5.6)):
    for dy, dz in ((0, 0), (.3, 0), (.15, .26)):
        tr.tube([(-w, 6.5 + dy, z + dz), (w, 6.5 + dy, z + dz)], .025, "truss", seg=6)
    for i in range(int(w * 4)):
        x = -w + i * .5
        tr.tube([(x, 6.5, z), (x + .25, 6.8, z), (x + .5, 6.5, z)], .012, "truss", seg=4)
        tr.tube([(x, 6.5, z), (x + .25, 6.65, z + .26), (x + .5, 6.8, z)], .012, "truss", seg=4)
for i, x in enumerate((-4.6, -2.8, -.95, .95, 2.8, 4.6)):
    pink = i % 2
    c = "#ff86bd" if pink else "#7df5ea"
    aim = (x * .35, 0, 10.4)
    d = Vector((aim[0] - x, aim[1] - 6.2, aim[2] - 8.6))
    yaw = math.degrees(math.atan2(d.x, d.z))
    pit = math.degrees(math.atan2(-d.y, math.hypot(d.x, d.z)))
    tr.cyl(.13, .34, (x, 6.42, 8.6), "stage_black", r2=.17, seg=14, rot=(90 + pit, yaw, 0))
    m = place((x, 6.42, 8.6), (90 + pit, yaw, 0))
    tr.cyl(.15, .01, tuple(m @ Vector((0, .345, 0))), "neon_pink" if pink else "neon_teal", seg=14, rot=(90 + pit, yaw, 0))
    r.light(tuple(m @ Vector((0, .5, 0))), c, 15, 13, kind="spot", rot=(pit, yaw, 0), angle=38)
    bmz = r.part("beam", loose=True, lm=0) if i == 0 else bmz
    bmz.lathe([(.15, .35), (1.05, 5.6)], (x, 6.42, 8.6), "beam_pink" if pink else "beam", 18, (90 + pit, yaw, 0), caps=False)
for s in (-1, 1):
    sp = r.part("speakers", (s * 5.7, 0, 9.2), (0, 180 + s * 24, 0), solid=True, touch=dict(sounds=["bell_deep"], volume=.4, pitch=.3, cooldown=.8))
    for k, (w, hh) in enumerate(((1.15, 1.2), (1.05, 1.0), (.9, .75))):
        y = (0, 1.22, 2.24)[k]
        sp.box((w, hh, .8), (0, y + hh / 2, 0), "speaker", (0, (-3, 4, -6)[k], 0), bevel=.03)
        m = place((0, y + hh / 2, 0), (0, (-3, 4, -6)[k], 0))
        rr = hh * .37
        sp.lathe([(0, .02), (rr * .3, .03), (rr * .35, .0), (rr * .92, .06), (rr, .075), (rr * 1.08, .06)], tuple(m @ Vector((0, 0, .39))), "cone", 24, (90, (-3, 4, -6)[k], 0), caps=False)
        sp.lathe([(rr * 1.08, .0), (rr * 1.12, .03), (rr * 1.08, .05)], tuple(m @ Vector((0, 0, .40))), "neon_teal" if k % 2 else "neon_pink", 28, (90, (-3, 4, -6)[k], 0), caps=False)


def leek(p, s=1, at=(0, 0, 0), rot=(0, 0, 0)):
    m = place(at, rot, s)
    q = lambda *v: tuple(m @ Vector(v))
    p.curve([q(0, -.32, 0), q(0, -.1, .004), q(0, .12, 0)], [.017 * s, .016 * s, .018 * s], "leek_white", seg=10)
    p.ball(.021 * s, q(0, -.325, 0), "leek_white", (1, .6, 1), 10)
    for i in range(5):
        a = (i - 2) * .30
        p.sheet(lambda u, v: q(math.sin(a) * v * .42 + (u - .5) * .062 * (1 - v * .75), .09 + .50 * v * math.cos(a) - .16 * abs(a) * v * v, .012 * (i - 2) + .03 * math.sin(v * 3) * (i % 2 - .5) + .012 * abs(u - .5)), 2, 7, "leek_green", both=True)


for i, (x, z, t) in enumerate(((-1.35, 9.6, 80), (1.55, 9.9, -70), (.6, 5.2, 88))):
    y = SH + .06 if z > 7 else .06
    l = r.part("leek", (x, y, z), (t, 40 * i, 0), grab=dict(name="Leek", mass=.25, tags_out=["Weapon", "ConsumableFood"], sounds=["cloth_1"], tip=[0, 0, 0], radius=.22), touch=dict(sounds=["squeak", "bite"], volume=.3, burst="notes", count=2))
    leek(l)
sg = r.part("leek_sign", (-4.9, 5.6, 4.9), idle=dict(spin=[0, 26, 0], bob=[0, .1, 0], period=5), lm=0)
leek(sg, 3.2, (0, 0, 0), (0, 0, 24))
# Something to wave.
rk = r.part("stick_rack", (3.3, 0, 3.7), (0, -32, 0), solid=True)
f.table(rk, (0, 0, 0), (1.3, .8, .5), "stage_black", "truss")
m = place((3.3, 0, 3.7), (0, -32, 0))
for i in range(8):
    g = r.part("glowstick", tuple(m @ Vector((-.5 + i * .143, .815, .0))), (90, -32 + rng.uniform(-6, 6), 0), grab=dict(name="Glowstick", mass=.1, sounds=["tink_0"], home_after=60), flash=dict(slot="neon_teal" if i % 2 else "neon_pink", colour="#e0fffb" if i % 2 else "#ffd0e6", power=1.8, fade=.8, sounds=[], burst="notes", count=1))
    g.cyl(.013, .12, (0, -.16, 0), "stage_black", seg=9)
    g.lathe([(.012, -.04), (.014, 0), (.014, .2), (.008, .215), (0, .217)], (0, 0, 0), "neon_teal" if i % 2 else "neon_pink", 9)
# The crowd's side: rails to lean on, a riser to be tall on, a seat for the shy.
rl = r.part("rails", solid=True)
for s in (-1, 1):
    pts = [(s * (.7 + k * .55), 1.02 + .02 * math.sin(k), 6.05 + .13 * k * k * .35) for k in range(6)]
    rl.curve(pts, .032, "truss", seg=8, steps=3)
    rl.curve([(x, .5, z) for x, _, z in pts], .02, "truss", seg=6, steps=3)
    for k in (0, 2, 5):
        rl.tube([(pts[k][0], 0, pts[k][2]), pts[k]], .028, "truss", seg=7)
rz = r.part("riser", solid=True)
rz.prism([(-6.2, 4.0), (-4.1, 3.4), (-3.7, 5.6), (-6.4, 6.6)], .32, (0, 0, 0), "stage_black", bevel=.015)
f.sofa(r.part("booth", (5.2, 0, 5.3), (0, -62, 0), solid=True), (0, 0, 0), 0, 1.9, "velvet_blue", "truss")
for x in (-.42, .42):
    p = place((5.2, 0, 5.3), (0, -62, 0)) @ Vector((x, .46, .02))
    r.spot("seat", tuple(p), (0, -62, 0), name="booth")
nt = r.part("notes", lm=0)
for i in range(13):
    a = i * 2.4
    x, y, z = (-1) ** i * rng.uniform(3.8, 6.6), rng.uniform(2.6, 5.6), rng.uniform(2.2, 8)
    N_ = r.part("floating_note", (x, y, z), (0, rng.uniform(-40, 40), 0), idle=dict(bob=[.05, .16, .05], rock=[0, 14, 7], period=rng.uniform(4, 8), offset=rng.random()), flash=dict(colour="#ffffff", power=1.2, fade=1.4, sounds=[f"chime_{i % 6}"], volume=.5, burst="notes", count=3), lm=0)
    mt = "neon_teal" if i % 3 else "neon_pink"
    N_.ball(.075, (0, 0, 0), mt, (1.25, .85, .5), 12, (0, 0, 20))
    N_.box((.016, .40, .016), (-.082, .2, 0), mt, bevel=.003)
    if i % 2:
        N_.ball(.075, (-.30, -.03, 0), mt, (1.25, .85, .5), 12, (0, 0, 20))
        N_.box((.016, .40, .016), (-.382, .17, 0), mt, bevel=.003)
        N_.box((.32, .05, .018), (-.232, .385, 0), mt, (0, 0, -5.7), bevel=.004)
    else:
        N_.curve([(-.082, .39, 0), (-.16, .31, 0), (-.15, .19, 0)], [.018, .014, .004], mt, seg=6)
r.light((0, 5.4, 4.0), "#a8e4f0", 17, 13, bulb=.6)
r.light((0, 2.2, 1.6), "#ffb0d0", 6, 8, bulb=.4)
r.light((0, 4, 13.0), "#4ff0e2", 4, 8, bulb=.6)
f.home_mat(r, (0, .005, 1.3), 0, "ribbon_teal", "tie")
r.spawn((0, .03, 1.3), 0)
r.spot("sound", (0, 3, 11.5), clip="loop_stage", volume=.5, reach=20, near=6)
r.spot("bits", (0, 3, 9), of="stars", size=[10, 5, 8], colour="#9ffff4", rate=10)
r.spot("probe", (0, 2.2, 7), size=[15, 7.8, 14.6], centre=[0, 1.7, 0])
r.air(ambient="#6f97a8", fog="#16323a", density=.012, bounds=((0, 3.8, 7.1), (15.6, 8, 15)))
# On the landing: leeks for the encore. Take one in.
p = r.part("porch_bucket", (-1.40, 0, -.50), porch=True, solid=True)
p.lathe([(.13, 0), (.14, .015), (.18, .34), (.19, .35), (.17, .35), (.13, .03), (0, .03)], (0, 0, 0), "ribbon_teal", 22)
p.lathe([(.158, .15), (.170, .23)], (0, 0, 0), "tie", 22, caps=False)
for k in range(6):
    a = k * 1.05
    leek(p, .92 + .1 * (k % 3), (math.cos(a) * .07, .37, math.sin(a) * .07), (math.sin(a) * 11, k * 50, -math.cos(a) * 11))
s = r.part("porch_star", (1.38, .30, -.46), porch=True, lamp=dict(bulb="neon_teal", light=dict(colour="#5ff2e6", power=.9, reach=2.6, at=[0, 0, -.2], bulb=.08)))
pts = [(math.cos(math.radians(90 + 36 * k)) * (.27 if k % 2 == 0 else .12), math.sin(math.radians(90 + 36 * k)) * (.27 if k % 2 == 0 else .12), 0) for k in range(11)]
s.tube(pts, .014, "neon_teal", seg=6)
s.tube([(x * .72, y * .72, -.01) for x, y, _ in pts], .009, "neon_pink", seg=5)
r.spot("bunny", (-5.0, .02, 6.6), (0, 110, 0))
r.save()
