"""What is painted and woven for the dinner: the family in oils, large enough to be looked at from an arm away, and the cloth.
Run with any Python that has numpy and Pillow; with a number, it paints that one alone and shows it nowhere else. With the word
"weave" it leaves the family alone and makes only the cloth and the gilding.
Writes Assets/Udurgh/Rooms/AccordDinner/Textures.

The shapes of the cars are those in Art/lib/make_portraits.py, drawn there by hand from published sizes. Here each is given
a side that curves, stood in the light of its own evening, and painted over with a brush in four sizes. There is one sitter
more than there: the next in line, who hangs by the door under a sheet."""
import math
import pathlib
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = pathlib.Path(__file__).resolve()
OUT = HERE.parents[3] / "Assets/Udurgh/Rooms/AccordDinner/Textures"
painter = HERE.parents[2] / "lib/make_portraits.py"
studio = {"__file__": str(painter), "__name__": "studio"}
exec(compile(painter.read_text(encoding="utf-8").split("def portrait(")[0], str(painter), "exec"), studio)  # the sitters and the tools, none of the painting
CARS, spline, noise, hexa = studio["CARS"], studio["spline"], studio["noise"], studio["hexa"]
CARS.append(
    dict(l=4.88, wb=2.83, fo=.95, r=.345, paint="#c4ccd2", sky=("#2c2f4a", "#e0a878"), trim="body", bumper=(.20, .50), doors=(1.44, 2.62, 3.60), handles=(2.46, 3.42),
         top=[(.05, .44), (.04, .70), (.04, .70), (.20, .83), (.76, .955), (1.30, 1.015), (1.30, 1.015), (2.02, 1.355), (2.36, 1.44), (2.80, 1.448), (3.30, 1.39), (3.86, 1.21), (4.40, 1.065), (4.40, 1.065), (4.74, 1.03), (4.74, 1.03), (4.84, .76), (4.82, .44)],
         glass=[[(1.60, 1.015), (2.12, 1.325), (2.55, 1.385), (2.58, 1.035)], [(2.65, 1.035), (2.63, 1.387), (3.18, 1.345), (3.62, 1.215), (4.02, 1.085), (3.86, 1.055)]], lamp="swept", tail=(.76, .98), hub="spokes", strip=.62))
W, H = 1600, 1008
M = W / 6.1        # pixels in a metre of car
GROUND = .20       # of the height, under the wheels
ease = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
step = lambda x, a, b: ease((x - a) / (b - a))


def blur(a, r):
    """Of an array from 0 to 1, with a radius in pixels."""
    k = int(3 * r) + 2
    b = np.pad(a, k, mode="edge")
    f = np.fft.rfft2(b) * np.exp(-2 * (math.pi * r) ** 2 * (np.fft.fftfreq(b.shape[0])[:, None] ** 2 + np.fft.rfftfreq(b.shape[1])[None] ** 2))
    return np.fft.irfft2(f, b.shape)[k:-k, k:-k]


def scene(c, seed):
    """The sitter and the evening, before any brush. The light comes from the front of the car and from above."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    x0, gy = (W - c["l"] * M) / 2, H * (1 - GROUND)
    X, Y = (xx - x0) / M, (gy - yy) / M
    px = lambda p: (x0 + p[0] * M, gy - p[1] * M)
    zenith, glow = hexa(c["sky"][0]) / 255, hexa(c["sky"][1]) / 255
    sun = glow * .55 + np.array([1, .86, .62]) * .45

    def mask(pts, soft=.8):
        m = Image.new("L", (W * 2, H * 2))
        ImageDraw.Draw(m).polygon([(2 * a, 2 * b) for a, b in map(px, pts)], fill=255)
        return blur(np.asarray(m.resize((W, H), Image.BOX), float) / 255, soft)

    def stroke(pts, wide, soft=.8):
        m = Image.new("L", (W * 2, H * 2))
        ImageDraw.Draw(m).line([(2 * a, 2 * b) for a, b in map(px, pts)], fill=255, width=max(2, int(wide * M * 2)), joint="curve")
        return blur(np.asarray(m.resize((W, H), Image.BOX), float) / 255, soft)

    lay = lambda img, m, col: img * (1 - m[..., None]) + col * m[..., None]

    # The sky: brightest behind the sitter, with cloud lit from under.
    n1, n2, n3 = noise(W, H, 520, 5), noise(W, H, 210, 5), noise(W, H, 60, 4)
    leaf, clump = noise(W, H, 34, 4), noise(W, H, 120, 5)
    far = np.hypot((xx - W * .36) / W, (yy - H * .60) / H * .9)
    t = ease(1.15 - far * 1.55)
    img = zenith * .55 * (1 - t[..., None]) + sun * 1.02 * t[..., None]
    bank = np.asarray(Image.fromarray(((n1 * .65 + n2 * .35) * 255).astype("uint8")).resize((W * 2, H)).crop((0, 0, W, H)), float) / 255
    cloud = step(bank, .47, .66)
    under = np.clip((np.roll(bank, 10, 0) - np.roll(bank, -10, 0)) * 5 + .35, 0, 1)
    img = lay(img, cloud * .80, zenith * .42 + (sun * .95 - zenith * .1) * (under * (.25 + .75 * t))[..., None])
    # Hills, each nearer one darker and less blue.
    for k, (base, amp) in enumerate(((.605, .050), (.655, .042), (.705, .026))):
        line = H * base - H * amp * (np.sin(xx[0] / W * (3.3 + 1.9 * k) + seed + 2 * k) + .28 * np.sin(xx[0] / W * (13 + 5 * k) + seed * 2 + k) + .07 * np.sin(xx[0] / W * 71 + k))
        hill = (zenith * (.60 - .16 * k) + np.array([.20, .23, .13]) * (.35 + .25 * k)) * (.70 + .6 * n2[..., None]) + sun * (.20 - .06 * k) * step(n2, .5, .75)[..., None]
        img = lay(img, step(yy - line[None], -1.5, 1.5), hill)
    # Two great trees at one side, as there are in every portrait of anybody with land.
    for tx, ty, big in ((.965, .27, .205), (1.03, .47, .185), (.905, .455, .075), (.93, .56, .070), (-.045, .50, .125), (-.01, .60, .075)):
        d = np.hypot((xx / W - tx) / big, (yy / H - ty) / big / 1.35)
        crown = step(1.10 - d + (clump - .5) * .85 + (leaf - .5) * .75, .06, .20) * step(1.75 - d, 0, .2)
        lit = step((clump - .5) * 1.5 + (leaf - .5) * 1.9 + (tx - xx / W) / big * .55 + (ty - yy / H) / big * .45, -.10, .95)
        img = lay(img, crown * .97, np.array([.055, .062, .032]) + (np.array([.30, .25, .09]) * .8 + sun * .12) * lit[..., None])
    for tx, wide in ((.948, .013), (1.0, .012)):
        trunk = step(wide * (1 + .8 * step(yy / H, .62, .80)) - np.abs(xx / W - tx - .008 * np.sin(yy / 60)), 0, .003) * step(yy / H, .44, .52) * step(.795 - yy / H, 0, .01)
        img = lay(img, trunk, np.array([.075, .055, .040]) * (1 + 1.6 * step(tx - xx / W, 0, wide)[..., None]))
    # Grass, then the road, which is wet enough to hold some of the sky.
    grass = (np.array([.17, .165, .07]) * (.55 + .8 * n3[..., None]) + sun * .10 * step(n2, .5, .7)[..., None])
    img = lay(img, step(yy, H * .735, H * .742 + 5 * n3), grass)
    near = np.clip((yy - H * .765) / (H * .235), 0, 1)
    road = (np.array([.30, .235, .17]) * (.62 + .5 * n2[..., None]) + sun * .22 * (step(n1, .42, .62) * (1 - near))[..., None]) * (1.12 - .72 * near[..., None])
    img = lay(img, step(yy + 5 * n3, H * .764, H * .772), road)
    for y, w_ in ((.905, .020), (.835, .008)):
        img = lay(img, .5 * step(w_ - np.abs(yy / H - y - .012 * (n1 - .5) * 3), 0, w_) * step(n3, .28, .5), img * .60)

    # The body. How far it leans back at each height is its section; at the outline it turns away altogether.
    ax = (c["fo"], c["fo"] + c["wb"])
    sill = .215
    body = mask(spline(c["top"]) + [(c["l"] - .10, .30), (c["l"] - .26, sill + .02), (.32, sill), (.14, .26)])
    arch = np.zeros((H, W))
    for a in ax:
        arch = np.maximum(arch, step(c["r"] + .058 - np.hypot(X - a, Y - c["r"]), -.004, .004) * (Y > .1))
    belt = c["glass"][0][0][1]
    crease = belt - .15 + .030 * (X / c["l"] - .5)
    lean = np.where(Y > belt - .015, .44 + .30 * (Y - belt), np.where(Y > crease, .10 + .62 * np.clip((Y - crease) / .14, 0, 1) ** 1.5, .30 * np.clip(1 - (crease - Y) / .09, 0, 1) ** 2 - .06 - .16 * np.clip((crease - Y - .10) / .30, 0, 1) - .55 * np.clip((.36 - Y) / .15, 0, 1) ** 1.6))
    sx, sy = np.zeros((H, W)), blur(lean, 1.3)
    for form, wide, turn in ((body, .055, 1.5), (body, .16, .75), (1 - arch, .016, .8)):
        b = blur(form, wide * M)
        dy, dx = np.gradient(b)
        k = np.hypot(dx, dy) + 1e-9
        e = np.clip((1 - b) * 2, 0, 1) ** 1.6 * turn
        sx, sy = sx - dx / k * e, sy + dy / k * e
    nz = 1 / np.sqrt(1 + sx ** 2 + sy ** 2)
    nx, ny = sx * nz, sy * nz
    ry, rx = 2 * nz * ny, 2 * nz * nx
    # What stands across the road from it, as its side gives it back: sky, a dark line of trees, and the road.
    paint = (hexa(c["paint"]) / 255) ** 1.25
    wob = (n1 - .5) * .10
    up = step(ry + wob, .10, .24)[..., None]
    sky_ = zenith * .75 + (sun * 1.1 - zenith * .35) * (1 - np.clip(ry, 0, 1))[..., None] ** 1.5
    land = np.array([.055, .058, .045]) * (1 - step(-ry, .02, .20)[..., None]) + np.array([.34, .26, .18]) * step(-ry, .02, .40)[..., None] * (1 - .6 * step(-ry, .5, .95)[..., None])
    mirror = sky_ * up + land * (1 - up)
    fres = .17 + .50 * (1 - nz) ** 2
    lamp = np.clip(-.42 * nx + .72 * ny + .55 * nz, 0, 1)
    spec = np.clip(-.30 * nx + .55 * ny + .78 * nz, 0, 1) ** 60
    dirt = 1 - .35 * np.clip((.42 - Y) / .2, 0, 1)
    coat = lambda col: (col * (.20 * (.6 + .4 * ny) + 1.02 * lamp)[..., None] * (.75 + .25 * sun) + mirror * (1.25 * fres)[..., None] + sun * (.75 * spec)[..., None]) * dirt[..., None]
    skin = coat(paint)

    # Its shadow, and what light comes back from under it.
    s = np.exp(-(np.abs((X - c["l"] / 2 - .05) / (c["l"] * .515)) ** 7)) * np.exp(-((Y + .045) / np.where(Y > -.045, .30, .085)) ** 2)
    img = img * (1 - .93 * s[..., None])
    img = lay(img, .10 * blur(body, 16)[::-1][(np.clip(2 * (H - 1 - gy) - (H - 1 - yy) + 0, 0, H - 1)).astype(int), xx.astype(int)] * step(yy, gy + .05 * M, gy + .12 * M) * step(n2, .3, .6), skin.mean((0, 1)) * 1.3)
    img = lay(img, np.maximum(arch * step(Y, .02, .10), mask([(.40, .15), (.40, .40), (c["l"] - .4, .40), (c["l"] - .4, .15)], 3)), np.array([.018, .016, .016]))
    shell = body * (1 - arch)
    img = lay(img, shell, skin)

    def cut(pts, wide, k=.80):
        """A gap between panels: dark, with the light on its far lip."""
        nonlocal img
        img = lay(img, stroke(pts, wide) * shell * k, img * .16)
        img = lay(img, stroke([(x + wide * .9, y) for x, y in pts], wide * .55) * shell * .28, img * 1.2 + .10)

    shine = lambda col, lo, hi: col * (.30 + 1.0 * step(Y, lo, hi) - .55 * step(Y, (lo + hi) / 2 - .012, (lo + hi) / 2) * (1 - step(Y, (lo + hi) / 2, (lo + hi) / 2 + .02)))[..., None]
    steel = dict(chrome=np.array([.86, .82, .74]), black=np.array([.085, .085, .09]), body=None)[c["trim"]]
    # Windows: a frame, the far side seen through them, two headrests, and a slant of sky across.
    rows = [mask(g) for g in c["glass"]]
    frame = np.clip(sum(np.clip(blur(np.asarray(Image.fromarray((m * 255).astype("uint8")).filter(ImageFilter.MaxFilter(11 if c["trim"] != "body" else 9)), float) / 255, .7), 0, 1) for m in rows), 0, 1)
    img = lay(img, frame * body, shine(steel, belt, belt + .4) if c["trim"] == "chrome" else np.array([.03, .03, .032]))
    pane = np.clip(sum(rows), 0, 1)
    glass = np.array([.030, .036, .036]) + sun * .34 * np.exp(-((Y - belt - .13) / .085) ** 2)[..., None] * step(n2, .25, .6)[..., None]
    for a in (1.12, 2.02):
        seat = step(.150 - np.hypot(X - ax[0] - a, (Y - belt - .07) * .95), -.01, .012)
        glass = lay(glass, np.maximum(seat, step(.20 - np.abs(X - ax[0] - a), 0, .03) * step(belt + .06 - Y, 0, .02)), np.array([.022, .020, .020]))
    slant = np.clip(np.sin((X + Y * 1.15) * 3.1 + seed) * 2.2 - 1.05, 0, 1) * (.35 + .65 * n2)
    glass = glass + (zenith * .55 + sun * .45) * (.10 + .52 * slant + .22 * step(Y, belt + .16, belt + .42))[..., None]
    img = lay(img, pane, glass)

    # Doors, handles, a strip along the side.
    d0 = c["doors"]
    for k, x in enumerate(d0):
        last = k == len(d0) - 1
        pts = [(x + .10, belt - .01), (x + .06, .74), (x - .10, .46), (x - .13, .25)] if last and x > ax[1] - .55 else [(x + (.05 if k == 0 else -.02), belt - .01), (x, .60), (x, .25)]
        cut(spline(pts, 6), .011)
    cut([(ax[0] + .42, .262), (ax[1] - .42, .262)], .010, .6)
    if steel is not None:
        img = lay(img, stroke([(ax[0] + .40, c["strip"]), (ax[1] - .40, c["strip"])], .032) * shell, shine(steel, c["strip"] - .016, c["strip"] + .016))
    for x in c["handles"]:
        grip = [(x - .085, belt - .10), (x + .085, belt - .10)]
        img = lay(img, stroke([(a, b - .017) for a, b in grip], .030, 2) * .75, img * .25)
        img = lay(img, stroke(grip, .026), shine(steel, belt - .113, belt - .087) if steel is not None else skin * 1.25 + .03)
    cowl = next(p for p, q in zip(c["top"][3:], c["top"][4:]) if p == q)
    cut([(cowl[0] - .02, cowl[1] - .040), (.60, c["top"][3][1] + .010), (.34, c["top"][3][1] - .055)], .008, .7)

    # Bumpers and lamps.
    b0, b1 = c["bumper"]
    for a, z in ((0.0, 1), (c["l"], -1)):
        inner = ax[0] - c["r"] - .062 if z > 0 else ax[1] + c["r"] + .062
        if steel is None:
            cut([(a + z * .05, b1), (inner, b1 + .015)], .009)
            img = lay(img, stroke([(a + z * .03, b1 - .10), (inner, b1 - .10)], .030, 3) * shell * .45, img * .35)
        else:
            bar = mask([(a, b0 + .03), (a - z * .015, (b0 + b1) / 2), (a, b1 - .03), (a + z * .03, b1), (inner, b1), (inner, b1 - .11), (a + z * .06, b0)])
            img = lay(img, bar, shine(steel, b0, b1) + mirror * .06)
            img = lay(img, stroke([(a + z * .02, b0 - .01), (inner, b1 - .13)], .05, 6) * shell * .5, img * .3)
    front = dict(round=[(.075, .57), (.075, .73), (.115, .73), (.115, .57)], square=[(.09, .59), (.09, .75), (.22, .755), (.22, .60)], popup=[(.085, .55), (.085, .62), (.30, .635), (.30, .56)],
                 slim=[(.10, .585), (.115, .665), (.40, .715), (.38, .60)], swept=[(.12, .62), (.18, .71), (.62, .84), (.52, .69), (.30, .615)])[c["lamp"]]
    if c["fo"] >= .95 and c["lamp"] == "swept":
        front = [(x, y + .03) for x, y in front]
    m = mask(front)
    lo, hi = min(p[1] for p in front), max(p[1] for p in front)
    img = lay(img, np.clip(blur(m, 3) * 2.2, 0, 1) * shell * .7, img * .22)
    img = lay(img, m, np.array([.90, .84, .70]) * (.34 + .55 * step(Y, lo, hi) * (.6 + .4 * np.sin(X * 95)) + .30 * step(n3, .5, .7))[..., None])
    corner = mask([(x * .36 + front[-2][0] * .64, y * .92 + (lo + hi) / 2 * .08) for x, y in front] if c["lamp"] != "round" else [(.24, .60), (.24, .66), (.38, .665), (.38, .605)])
    img = lay(img, corner * .92, np.array([.74, .32, .06]) * (.45 + .75 * step(Y, lo, hi))[..., None])
    t0, t1 = c["tail"]
    e = c["l"] - .055
    m = mask([(e - .24, t0 + .025), (e - .20, t1 - .02), (e - .02, t1), (e + .04, t0)]) * body
    img = lay(img, np.clip(blur(m, 3) * 2.2, 0, 1) * shell * .6, img * .25)
    img = lay(img, m, np.array([.60, .045, .03]) * (.35 + .95 * step(Y, t0, t1))[..., None] + sun * .30 * (step(Y, t1 - .055, t1 - .035) * (1 - step(Y, t1 - .035, t1 - .02)))[..., None])
    # The mirror on the door.
    mx, my = c["glass"][0][0]
    q = np.hypot((X - mx - .085) / .088, (Y - my - .075) / .056)
    img = lay(img, step(1.08 - q, 0, .12), (coat(paint) if steel is None else np.ones(3) * .05) * .2 + (paint if steel is None else np.ones(3) * .10) * (.35 + 1.0 * step(Y, my + .05, my + .13))[..., None])

    # Wheels: a tyre that is round, a rim with a lip, a face set back behind it, and the arch's shade over the top.
    for a in ax:
        dx, dy = X - a, Y - c["r"]
        rr, th = np.hypot(dx, dy) / c["r"], np.arctan2(dy, dx)
        light = np.clip(.5 + .5 * np.cos(th - 2.15), 0, 1)
        wall = np.sin(np.clip((rr - .64) / .36, 0, 1) * math.pi) ** .8
        tyre = np.array([.050, .047, .046]) * (.35 + 1.7 * wall * (.35 + .65 * light))[..., None] + sun * (.05 * wall * light ** 3)[..., None]
        tyre = tyre * (1 - .5 * np.exp(-((rr - .82) / .012) ** 2)[..., None])
        metal = np.array([.66, .64, .60]) * (.24 + .80 * np.clip(.5 + .5 * np.sin(th * 1 - .5 + rr * 2.4), 0, 1) ** 1.3)[..., None]
        if c["hub"] == "spokes":
            n = 7 if c["r"] < .33 else 5
            w_ = np.cos(th * n + a)
            gap = step(-w_, .10 - .25 * rr, .26 - .25 * rr) * step(rr, .20, .24) * step(.545 - rr, 0, .03)
            edge = step(np.sin(th * n + a) * np.sign(np.sin(th - 2.15 + math.pi)), .2, .9) * .35
        elif c["hub"] == "slots":
            gap, edge = step(-np.cos(th * 10), .15, .45) * step(rr, .39, .41) * step(.52 - rr, 0, .02), 0 * rr
        else:
            gap, edge = np.maximum(step(-np.cos(th * 5), .82, .90) * step(rr, .30, .33) * step(.50 - rr, 0, .02), .8 * np.exp(-((rr - .535) / .012) ** 2)), 0 * rr
        metal = metal * (1 - .35 * edge[..., None])
        metal = lay(metal, gap, np.array([.030, .028, .028]))
        lip = np.exp(-((rr - .605) / .026) ** 2)
        metal = metal * (1 - .5 * np.exp(-((rr - .56) / .02) ** 2)[..., None]) + np.array([.80, .77, .70]) * (lip * (.12 + .80 * light ** 2))[..., None]
        cap = step(.135 - rr, 0, .02)
        metal = lay(metal, cap, np.array([.5, .48, .45]) * (.35 + .9 * np.clip(.5 + (dy - dx) / c["r"] * 3.5, 0, 1))[..., None])
        wheel = lay(tyre, step(.645 - rr, 0, .012), metal)
        wheel = wheel * (1 - .82 * step(dy / c["r"] + .16 * np.abs(dx) / c["r"], .30, 1.0) ** 1.2)[..., None]
        img = lay(img, step(1.0 - rr, 0, .02), wheel)
    return np.clip(img, 0, 1.15)


def brushed(img, seed):
    """Laid on in strokes, broad ones first; the smaller ones only where the broad ones left something wrong. They follow the edge of what they paint."""
    rng = np.random.default_rng(seed)
    goal = np.clip(img, 0, 1)
    ground = Image.fromarray((np.stack([blur(goal[..., k], 14) for k in range(3)], -1).clip(0, 1) * 255).astype("uint8"))
    body = Image.new("L", (W, H), 90)      # how thick it lies
    lum = goal @ np.array([.3, .59, .11])
    for size, cover, keen in ((30, 1.5, 0), (15, 1.6, .030), (8, 1.7, .022), (4, 1.5, .018), (2, 1.6, .016)):
        aim = np.stack([blur(goal[..., k], size * .45) for k in range(3)], -1) if size > 2 else goal
        now = np.asarray(ground, float) / 255
        wrong = blur(np.abs(now - aim).max(-1), size * .5)
        soft = blur(lum, size * .9 + 1)
        gy_, gx_ = np.gradient(soft)
        n = int(W * H / (size * size * 3.2) * cover)
        xs, ys = rng.uniform(0, W, n), rng.uniform(0, H, n)
        d, db = ImageDraw.Draw(ground), ImageDraw.Draw(body)
        for x, y in zip(xs, ys):
            i, j = int(y), int(x)
            if wrong[i, j] < keen:
                continue
            g = math.hypot(gx_[i, j], gy_[i, j])
            a = math.atan2(gx_[i, j], -gy_[i, j]) if g > .0012 else rng.normal(.25, .5)
            a += rng.normal(0, .10)
            long_ = size * rng.uniform(1.6, 3.6) * (1 if size > 4 else 1.5)
            col = np.clip(aim[i, j] * (1 + rng.normal(0, .045)) + rng.normal(0, .010, 3), 0, 1)
            col = tuple(int(v * 255) for v in col)
            bend = rng.normal(0, .25)
            pts = [(x - long_ * math.cos(a - bend) * .5, y - long_ * math.sin(a - bend) * .5), (x, y), (x + long_ * math.cos(a + bend) * .5, y + long_ * math.sin(a + bend) * .5)]
            d.line(pts, fill=col, width=max(1, int(size * rng.uniform(.75, 1.15))), joint="curve")
            # Every hair of the brush leaves its own line, a little lighter or darker.
            if size >= 8:
                for _ in range(3):
                    o = rng.uniform(-.4, .4) * size
                    k = rng.uniform(.88, 1.13)
                    d.line([(u - o * math.sin(a), v + o * math.cos(a)) for u, v in pts], fill=tuple(min(255, int(v * k)) for v in col), width=1 + size // 15)
            db.line(pts, fill=int(rng.uniform(60, 190)), width=max(1, int(size * .8)))
    a = np.asarray(ground.filter(ImageFilter.GaussianBlur(.5)), float) / 255
    thick = blur(np.asarray(body, float) / 255, .9)
    a = a * (1 + .50 * (np.roll(thick, -1, 0) - np.roll(thick, 1, 0)))[..., None]
    # Varnish, gone the colour of tea, and less light towards the frame.
    y, x = np.mgrid[0:H, 0:W]
    v = np.exp(-(((x / W - .47) / .60) ** 4 + ((y / H - .60) / .62) ** 4) * .8)[..., None]
    a = a * (.62 + .44 * v) * np.array([1.05, .99, .86]) + np.array([.012, .008, .003])
    return Image.fromarray((np.clip(a, 0, 1) ** .92 * 255).astype("uint8"))


def portrait(i):
    im = brushed(scene(CARS[i], 3 + i), 60 + i)
    return im if i % 2 == 0 else im.transpose(Image.FLIP_LEFT_RIGHT)  # every other one hangs on the other wall, and they all look at the guest


if len(sys.argv) > 2:
    portrait(int(sys.argv[1])).save(sys.argv[2], quality=92)
    sys.exit()
OUT.mkdir(exist_ok=True)
ROWS = (0, 683, 1365, 2048)
first, later = Image.new("RGB", (2048, 2048)), Image.new("RGB", (1024, 2048))
for i in range(0 if "weave" in sys.argv else len(CARS)):
    row = i // 2 if i < 6 else i - 6
    im = portrait(i).resize((1024, ROWS[row + 1] - ROWS[row]), Image.LANCZOS)
    (first if i < 6 else later).paste(im, (1024 * (i % 2) if i < 6 else 0, ROWS[row]))
if "weave" not in sys.argv:
    first.save(OUT / "family_x.jpg", quality=90)
    later.save(OUT / "family_later_x.jpg", quality=90)


# The cloth: white on white. A net of ogees with a flower in each, that shows by how the threads lie and hardly by its colour.
# The room lays it a third of a metre to the repeat. It is the same turned a quarter round, mirrored, or moved by half of itself both
# ways, and the room counts on that to carry it over the edge of a table and round its corners.
N = 1024
rng = np.random.default_rng(5)
y, x = np.mgrid[0:N, 0:N] / N
figure = np.zeros((N, N))
soft = lambda d, k=60: np.clip(d * k + .5, 0, 1)
for ox, oy, big in ((0, 0, 1), (.5, .5, 1), (.5, 0, .46), (0, .5, .46)):
    u, v = (x + ox + .5) % 1 - .5, (y + oy + .5) % 1 - .5
    rr, th = np.hypot(u, v) / big, np.arctan2(v, u)
    for n, r0, r1, turn in ((8, .046, .118, 0), (8, .112, .186, math.pi / 8)):
        petal = r0 + (r1 - r0) * np.abs(np.cos((th + turn) * n / 2)) ** .7
        rib = np.abs(rr * np.sin(((th + turn + math.pi / n) % (2 * math.pi / n)) - math.pi / n))
        vein = np.abs(np.sin((rr * 120 - np.abs(rib) * 260))) ** 6 * soft((rib - .006) * big, 200)
        figure = np.maximum(figure, soft((petal - rr) * big, 160) * soft((rr - r0 - .005) * big, 160) * (1 - .75 * soft((.0030 - rib) * big, 260)) * (1 - .45 * vein))
    seeds = np.cos(rr * 420) * np.cos(th * 12)
    figure = np.maximum(figure, soft((.036 - rr) * big, 160) * (.55 + .45 * (seeds > 0)))
    if big == 1:  # a sprig on each side of the big one: three leaves on a stalk
        for q_ in range(4):
            a, b = (u, v, -u, -v)[q_], (v, -u, -v, u)[q_]
            figure = np.maximum(figure, soft(.0022 - np.abs(b), 300) * soft(.075 - np.abs(a - .245), 200) * (a > .19))
            for side, start, long_ in ((0, .245, .062), (1, .215, .058), (-1, .215, .058)):
                along, off = (a - start) * math.cos(side * .85) + b * math.sin(side * .85), -(a - start) * math.sin(side * .85) + b * math.cos(side * .85)
                t = np.clip(along / long_, 0, 1)
                figure = np.maximum(figure, soft(.0125 * np.sin(t ** .8 * math.pi) - np.abs(off), 260) * (.35 + .65 * soft(np.abs(off) - .0016, 400)))
# The net between them: two lines that run beside each other, and beads between those.
net = np.abs(np.cos(2 * math.pi * x) + np.cos(2 * math.pi * y)) / 2
clear = soft(np.minimum.reduce([np.hypot((x + ox + .5) % 1 - .5, (y + oy + .5) % 1 - .5) for ox, oy in ((.5, 0), (0, .5))]) - .098, 90)
figure = np.maximum(figure, soft(.020 - np.abs(net - .20), 60) * clear)
figure = np.maximum(figure, soft(.009 - np.abs(net - .275), 90) * clear)
figure = np.maximum(figure, soft(.050 - net, 60) * clear * (np.cos(2 * math.pi * 18 * (x + y)) * np.cos(2 * math.pi * 18 * (x - y)) > 0))
figure = blur(np.tile(figure, (3, 3)), .8)[N:2 * N, N:2 * N]
slub = np.zeros((N, N))
for axis in (0, 1):
    line = np.asarray(Image.fromarray(rng.normal(0, 1, (N, 12)).astype("float32")).resize((N, N), Image.BICUBIC), float).copy()
    line[:, -64:] = line[:, -64:] * np.linspace(1, 0, 64) + line[:, :1] * np.linspace(0, 1, 64)
    slub += line if axis else line.T
# The ground is woven one way and the figure the other: close to, one sees which.
i, j = np.mgrid[0:N, 0:N]
twill = np.where(figure > .5, ((i + 2 * j) % 4 < 2), ((2 * i + j) % 4 < 2)) * 2.0 - 1
tone = 227 + 21 * figure + 1.3 * slub + 2.0 * twill
Image.fromarray(np.clip(np.stack([tone, tone * .994, tone * .978], -1), 0, 255).astype("uint8")).save(OUT / "damask_c.jpg", quality=92)


# The gilding of the frames, as a carver's pattern sheet: rows of ornament, each .32 m to the repeat, and a flower for the corners. Rows,
# as fractions from the bottom: AccordDinner.py has the same list. What stands up is rubbed to the red ground; what lies deep is dirty.
S = 1024
high = np.zeros((S, S))        # in pixels
grime = np.zeros((S, S))       # 0 clean, 1 never dusted
yy, xx = np.mgrid[0:S, 0:S].astype(float) + .5
dome = lambda d: np.sqrt(np.clip(1 - d * d, 0, 1))


def row(top, tall, shape):
    """shape(along, across) with along in pixels and across from -1 at the top of the row to 1; gives height and dirt."""
    s = slice(top, top + tall)
    a, b = shape(xx[s], (yy[s] - top) / tall * 2 - 1)
    high[s], grime[s] = a, b


def leaves(a, b):
    """Laurel, bound: three leaves abreast, tips all one way, a ribbon round them four times."""
    h_, d_ = np.zeros_like(a), np.ones_like(a)
    for ox, oy, wide in ((0, -.52, .40), (0, .52, .40), (21.3, 0, .42)):
        u = ((a + ox) % 42.6667) / 42.6667
        w = wide * np.sin(np.clip(u, 0, 1) ** .72 * math.pi) ** .8 + 1e-3
        q = np.abs(b - oy) / w
        leaf = np.where(q < 1, (1 - q ** 2) * 6 + 4 - 3.4 * np.exp(-(q * w / .045) ** 2) + 2 * u, 0)
        h_, d_ = np.maximum(h_, leaf), np.where(leaf > h_, .15 + .6 * q ** 3, d_)
    bound = np.abs((a + 128) % 256 - 128)
    band = bound < 15
    h_ = np.where(band, 13 + 2 * np.cos(bound / 15 * math.pi * 3), h_)
    return h_, np.where(band, .2 + .5 * (bound > 12), d_)


def eggs(a, b):
    """Egg and dart."""
    u = ((a + 51.2) % 102.4 - 51.2)
    egg = np.hypot(u / 27, (b + .12) / .86)
    shell_ = np.abs(egg - 1.28)
    dart = np.clip(1 - np.abs(np.abs(u) - 51.2) / (9 * np.clip(1.1 - .75 * b, .1, 2)), 0, 1) * (b > -.92)
    h_ = np.maximum.reduce([dome(np.minimum(egg, 1)) * 15, np.clip(1 - shell_ / .15, 0, 1) ** .5 * 8 * (b > -.95), dart * 8])
    return h_, np.clip(1 - h_ / 6, 0, 1)


def beads(a, b):
    u = (a % 32) - 16
    d = np.hypot(u / 13.5, b / .84)
    return dome(np.minimum(d, 1)) * 11, np.clip((d - .75) / .3, 0, 1)


wander = np.tile(blur(np.random.default_rng(8).normal(0, 1, (S, S)), 9), (1, 1))
wander /= np.abs(wander).max()
row(0, 128, leaves)
row(128, 128, eggs)
row(256, 64, beads)
row(320, 128, lambda a, b: (1.2 * wander[320:448], .10 + 0 * a))
row(448, 64, lambda a, b: (0 * a, .85 + 0 * a))
# The flower, eight petals and eight behind them, as wide as the lower left quarter; the rest of the foot of the sheet is plain.
high[512:], grime[512:] = 1.2 * wander[512:], .10
u, v = (xx[512:, :512] - 256) / 250, (yy[512:, :512] - 256 - 512) / 250
rr, th = np.hypot(u, v), np.arctan2(v, u)
flower, dirt = np.zeros_like(u), np.full_like(u, .45)
for r0, r1, turn, base in ((.30, 1.0, math.pi / 8, 6), (.16, .74, 0, 16), (.0, .40, math.pi / 8, 24)):
    q = ((th + turn + math.pi / 8) % (math.pi / 4)) - math.pi / 8
    along, across = rr * np.cos(q), np.abs(rr * np.sin(q))
    t = np.clip((along - r0) / (r1 - r0), 0, 1)
    w = (.36 * (r1 ** .9)) * np.sin(np.clip(t * .82 + .16, 0, 1) * math.pi) ** .6
    k = across / np.maximum(w, 1e-3)
    petal = np.where((k < 1) & (along < r1), base + 13 * np.sqrt(np.clip(1 - k ** 2, 0, 1)) - 6 * np.exp(-(across / .022) ** 2) * (t < .9) + 7 * np.sin(t * math.pi * .9) + 1.5 * np.cos(k * 9), 0)
    flower, dirt = np.maximum(flower, petal), np.where(petal > flower, np.clip(.05 + .8 * k ** 4 + .5 * (1 - t) ** 4, 0, 1), dirt)
boss = rr < .150
flower = np.where(boss, 40 + 16 * dome(rr / .150) + 2.5 * np.cos(rr * 150) * np.cos(th * 9), flower)
high[512:, :512], grime[512:, :512] = flower, np.where(boss, .15 + .5 * (rr > .13), dirt)
# Light and dirt. Where a thing stands above what is round it, it has been dusted for a century; where it lies below, never.
wrap = lambda a, r_: blur(np.concatenate([a[:, -64:], a, a[:, :64]], 1), r_)[:, 64:-64]
near = np.zeros((S, S))
for top, foot in ((0, 128), (128, 256), (256, 320), (320, 448), (448, 512), (512, 1024)):
    near[top:foot] = high[top:foot] - wrap(high[top:foot], 7)
speck = np.tile(np.asarray(Image.fromarray(np.random.default_rng(9).random((256, 256)).astype("float32")).resize((S, S), Image.BICUBIC), float), (1, 1))
patch = noise(S, S, 150, 4)
deep = np.clip(grime * .85 + np.clip(-near / 7, 0, 1) * .8, 0, 1)
rubbed = np.clip((near - 2.2) / 5 + (patch - .60) * 1.3 + (speck - .5) * .5 - .25, 0, 1) * (1 - deep) * .75
rubbed[320:448] = np.clip((patch[320:448] - .64) * 3 + (speck[320:448] - .5) * .5, 0, 1) * .26
leafs = np.random.default_rng(3).normal(1, .018, 64)
lap = np.abs((xx + 6 * np.sin(yy / 37)) % 256 - 3) < 1.6    # gold comes in squares of eighty millimetres, and shows double where two overlap
gold = np.stack([leafs[(xx // 256).astype(int) + 4 * (yy // 128).astype(int)]] * 3, -1) * (.90 + .06 * np.clip(near / 8, -1, 1) + .035 * lap + .05 * (patch - .5))[..., None]
gold = gold * (1 - deep[..., None]) + np.array([.30, .27, .25]) * deep[..., None]
gold = gold * (1 - rubbed[..., None]) + np.array([.74, .47, .52]) * rubbed[..., None]
Image.fromarray((np.clip(gold, 0, 1) * 255).astype("uint8")).save(OUT / "gilt_c.jpg", quality=92)
fine = high + .5 * (speck - .5)
gx = (np.roll(fine, -1, 1) - np.roll(fine, 1, 1)) / 2
gy = np.gradient(fine, axis=0)
for edge in (0, 128, 256, 320, 448, 512, 1024):
    gy[max(0, edge - 2):edge + 2] = 0
flat = np.stack([-gx * .95, gy * .95, np.ones((S, S))], -1)
flat /= np.linalg.norm(flat, axis=-1, keepdims=True)
Image.fromarray(np.clip(flat * 127.5 + 127.5, 0, 255).astype("uint8")).save(OUT / "gilt_n.jpg", quality=93)
