"""Shared/Textures/portraits_x.jpg: eight cars in oils, four by two, for a dining room whose guest has a family.
Their shapes are drawn here by hand, from the published length, wheelbase and height of each and from looking at
photographs; no photograph is used. Run with any Python that has numpy and Pillow."""
import math
import pathlib

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

OUT = pathlib.Path(__file__).resolve().parents[2] / "Assets/Udurgh/Shared/Textures"
W, H, SS = 1080, 680, 2          # one canvas, 1.3 m by .82
M = W * SS / 5.55                # pixels in a metre of car
GROUND = .235                    # of the height, under the wheels
rng = np.random.default_rng(1976)
hexa = lambda s: np.array([int(s[i:i + 2], 16) for i in (1, 3, 5)], float)

# Metres. x from the front bumper back, y from the ground. A point given twice is a corner.
# top: over the car from the front of the bonnet to the tail. glass: the windows, one outline each.
CARS = [
    dict(l=4.125, wb=2.38, fo=.80, r=.285, paint="#c9a23e", sky=("#58706f", "#d8a56a"), trim="chrome", bumper=(.36, .50), doors=(1.42, 2.55), handles=(2.36,),
         top=[(.10, .52), (.08, .74), (.08, .74), (.14, .79), (.80, .875), (1.34, .92), (1.34, .92), (1.86, 1.26), (2.05, 1.318), (2.40, 1.335), (2.78, 1.315), (3.02, 1.255), (3.74, .945), (3.74, .945), (4.02, .885), (4.07, .74), (4.05, .50)],
         glass=[[(1.56, .93), (1.95, 1.235), (2.46, 1.262), (2.48, .93)], [(2.56, .93), (2.55, 1.262), (2.80, 1.245), (2.98, 1.19), (3.38, .965), (3.32, .93)]], lamp="round", tail=(.60, .80), hub="slots", strip=.60),
    dict(l=4.41, wb=2.45, fo=.87, r=.29, paint="#6d8fa0", sky=("#6f6a80", "#d9a08c"), trim="black", bumper=(.34, .52), doors=(1.46, 2.42, 3.20), handles=(2.27, 3.08),
         top=[(.10, .52), (.09, .76), (.09, .76), (.20, .80), (.90, .885), (1.42, .925), (1.42, .925), (1.98, 1.275), (2.14, 1.335), (2.60, 1.355), (3.02, 1.335), (3.18, 1.285), (3.60, .985), (3.60, .985), (4.26, .945), (4.33, .92), (4.33, .92), (4.36, .52)],
         glass=[[(1.66, .935), (2.05, 1.25), (2.38, 1.285), (2.40, .935)], [(2.47, .935), (2.46, 1.285), (2.94, 1.27), (3.08, 1.225), (3.30, .985), (3.26, .935)]], lamp="square", tail=(.62, .84), hub="disc", strip=.56),
    dict(l=4.535, wb=2.60, fo=.90, r=.295, paint="#e2d8c0", sky=("#40566a", "#caa27a"), trim="black", bumper=(.27, .52), doors=(1.40, 2.45, 3.28), handles=(2.29, 3.13),
         top=[(.07, .52), (.06, .63), (.06, .63), (.20, .69), (.80, .805), (1.34, .87), (1.34, .87), (2.04, 1.27), (2.22, 1.33), (2.66, 1.355), (3.10, 1.335), (3.28, 1.285), (3.74, .985), (3.74, .985), (4.38, .955), (4.44, .93), (4.44, .93), (4.48, .52)],
         glass=[[(1.60, .885), (2.10, 1.24), (2.42, 1.28), (2.43, .90)], [(2.50, .90), (2.49, 1.283), (3.02, 1.268), (3.18, 1.22), (3.48, .965), (3.44, .92)]], lamp="popup", tail=(.62, .86), hub="disc", strip=.55),
    dict(l=4.68, wb=2.72, fo=.94, r=.30, paint="#b8a68c", sky=("#5a4a5c", "#e0a070"), trim="body", bumper=(.27, .56), doors=(1.46, 2.54, 3.42), handles=(2.38, 3.26),
         top=[(.07, .54), (.09, .66), (.09, .66), (.24, .745), (.84, .86), (1.40, .915), (1.40, .915), (2.10, 1.30), (2.30, 1.365), (2.78, 1.39), (3.24, 1.365), (3.44, 1.31), (3.94, 1.005), (3.94, 1.005), (4.54, .975), (4.60, .945), (4.60, .945), (4.64, .54)],
         glass=[[(1.66, .925), (2.16, 1.27), (2.50, 1.318), (2.52, .94)], [(2.59, .94), (2.58, 1.32), (3.16, 1.305), (3.34, 1.25), (3.66, .99), (3.62, .955)]], lamp="slim", tail=(.66, .88), hub="spokes", strip=.60),
    dict(l=4.675, wb=2.715, fo=.95, r=.305, paint="#24564a", sky=("#6a7c74", "#e3c79a"), trim="body", bumper=(.24, .56), doors=(1.40, 2.52, 3.42), handles=(2.36, 3.27),
         top=[(.05, .50), (.10, .64), (.30, .765), (.84, .885), (1.36, .95), (1.36, .95), (2.02, 1.30), (2.30, 1.38), (2.74, 1.40), (3.20, 1.365), (3.46, 1.285), (3.98, 1.045), (3.98, 1.045), (4.40, 1.01), (4.56, .965), (4.64, .74), (4.64, .50)],
         glass=[[(1.60, .955), (2.10, 1.27), (2.48, 1.328), (2.50, .97)], [(2.57, .97), (2.56, 1.33), (3.12, 1.305), (3.36, 1.225), (3.68, 1.03), (3.62, .985)]], lamp="swept", tail=(.70, .92), hub="spokes", strip=.60),
    dict(l=4.81, wb=2.715, fo=.98, r=.31, paint="#7c1f28", sky=("#6e86a0", "#e8d2a4"), trim="body", bumper=(.24, .56), doors=(1.42, 2.58, 3.50), handles=(2.42, 3.35),
         top=[(.06, .48), (.08, .66), (.24, .79), (.80, .925), (1.34, .985), (1.34, .985), (2.04, 1.355), (2.30, 1.43), (2.78, 1.445), (3.26, 1.415), (3.52, 1.335), (4.00, 1.095), (4.00, 1.095), (4.56, 1.065), (4.69, 1.02), (4.75, .76), (4.75, .48)],
         glass=[[(1.60, .99), (2.12, 1.325), (2.52, 1.375), (2.55, 1.005)], [(2.62, 1.005), (2.60, 1.378), (3.18, 1.355), (3.42, 1.275), (3.70, 1.075), (3.64, 1.02)]], lamp="swept", tail=(.74, .98), hub="spokes", strip=.60),
    dict(l=4.813, wb=2.738, fo=.99, r=.32, paint="#4a6076", sky=("#3e3a52", "#c98a6a"), trim="body", bumper=(.22, .54), doors=(1.40, 2.56, 3.50), handles=(2.40, 3.36),
         top=[(.06, .46), (.07, .66), (.22, .80), (.74, .945), (1.24, 1.01), (1.24, 1.01), (1.96, 1.365), (2.26, 1.44), (2.70, 1.455), (3.18, 1.42), (3.60, 1.29), (4.10, 1.10), (4.10, 1.10), (4.50, 1.075), (4.68, 1.00), (4.75, .74), (4.74, .46)],
         glass=[[(1.52, 1.015), (2.06, 1.335), (2.50, 1.388), (2.53, 1.025)], [(2.60, 1.025), (2.58, 1.39), (3.10, 1.362), (3.44, 1.262), (3.78, 1.085), (3.70, 1.04)]], lamp="swept", tail=(.76, 1.00), hub="spokes", strip=.62),
    dict(l=4.93, wb=2.80, fo=1.00, r=.33, paint="#b9b6ae", sky=("#24384a", "#b78f86"), trim="body", bumper=(.22, .54), doors=(1.44, 2.64, 3.60), handles=(2.48, 3.45),
         top=[(.07, .46), (.06, .70), (.06, .70), (.24, .845), (.80, .985), (1.32, 1.035), (1.32, 1.035), (2.06, 1.39), (2.36, 1.465), (2.80, 1.478), (3.28, 1.445), (3.66, 1.33), (4.14, 1.13), (4.14, 1.13), (4.66, 1.105), (4.80, 1.07), (4.80, 1.07), (4.86, .78), (4.85, .46)],
         glass=[[(1.60, 1.035), (2.14, 1.355), (2.57, 1.41), (2.60, 1.055)], [(2.67, 1.055), (2.65, 1.412), (3.20, 1.385), (3.52, 1.29), (3.86, 1.115), (3.80, 1.07)]], lamp="swept", tail=(.78, 1.02), hub="spokes", strip=.64),
]


def spline(pts, steps=10):
    """Through every point; a point given twice stays sharp."""
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]
        if p1 == p2:
            continue
        d = math.dist(p1, p2)
        t1 = [(p2[k] - p0[k]) * d / (math.dist(p0, p1) + d) if p0 != p1 else p2[k] - p1[k] for k in (0, 1)]
        t2 = [(p3[k] - p1[k]) * d / (math.dist(p2, p3) + d) if p3 != p2 else p2[k] - p1[k] for k in (0, 1)]
        for s in range(steps):
            t = s / steps
            a, b, c, e = 2 * t ** 3 - 3 * t * t + 1, t ** 3 - 2 * t * t + t, -2 * t ** 3 + 3 * t * t, t ** 3 - t * t
            out.append(tuple(a * p1[k] + b * t1[k] + c * p2[k] + e * t2[k] for k in (0, 1)))
    return out + [pts[-1]]


def noise(w, h, cell, octaves=4):
    a = np.zeros((h, w))
    for o in range(octaves):
        c = max(2, cell / 2 ** o)
        g = rng.random((int(h / c) + 3, int(w / c) + 3))
        a += np.asarray(Image.fromarray((g * 255).astype("uint8")).resize((w, h), Image.BICUBIC), float) / 255 / 2 ** o
    return a / sum(1 / 2 ** o for o in range(octaves))


def brushed(a, r=4):
    """Kuwahara: every pixel takes the calmest of its four neighbourhoods, which is what a brush does to detail."""
    h, w, _ = a.shape
    p = np.pad(a, ((r + 1, r), (r + 1, r), (0, 0)), mode="edge")
    lum = p @ np.array([.3, .59, .11])
    S, S1, S2 = (np.cumsum(np.cumsum(q, 0), 1) for q in (p, lum, lum ** 2))
    best, out = np.full((h, w), 1e18), np.zeros_like(a)
    n = r + 1
    yy, xx = np.mgrid[0:h, 0:w] + r + 1
    for dy in (-r, 0):
        for dx in (-r, 0):
            y0, x0 = yy + dy - 1, xx + dx - 1
            box = lambda c: c[y0 + n, x0 + n] - c[y0, x0 + n] - c[y0 + n, x0] + c[y0, x0]
            m, m2 = box(S1) / n ** 2, box(S2) / n ** 2
            v = m2 - m * m
            take = v < best
            best[take] = v[take]
            out[take] = (box(S) / n ** 2)[take]
    return out


def portrait(c, left):
    w, h = W * SS, H * SS
    yy, xx = np.mgrid[0:h, 0:w]
    X0 = (w - c["l"] * M) / 2
    gy = h * (1 - GROUND)
    px = lambda p: (X0 + p[0] * M, gy - p[1] * M)
    X, Y = (xx - X0) / M, (gy - yy) / M

    # Weather, some hills, a road nobody else is on.
    n1, n2 = noise(w, h, 420), noise(w, h, 160)
    t = np.clip(yy / (h * .68), 0, 1)[..., None]
    img = hexa(c["sky"][0]) * (1 - t ** 1.3) + hexa(c["sky"][1]) * t ** 1.3
    img = img * (.72 + .62 * n1[..., None]) + 26 * (n2[..., None] - .5)
    for k, (base, col) in enumerate(((.50, .62), (.57, .46), (.63, .34))):
        ridge = h * base - h * .055 * np.sin(xx[0] / w * (3.1 + 1.7 * k) + 2.1 * k + c["l"] * 9) - h * .018 * np.sin(xx[0] / w * 17 + k * 4 + c["wb"] * 20)
        hill = (hexa(c["sky"][0]) * .55 + hexa("#4a5238") * .45) * col * (.75 + .5 * n2[..., None])
        img = np.where((yy > ridge[None])[..., None], hill, img)
    road = hexa("#6b5a45") * (.42 + .30 * n2[..., None]) * (1.15 - .55 * np.clip((yy - h * .70) / (h * .30), 0, 1)[..., None])
    img = np.where((yy > h * .70 + 5 * np.sin(xx / 90))[..., None], road, img)
    shade = np.exp(-((X - c["l"] / 2) / (c["l"] * .50)) ** 6) * np.exp(-((Y + .02) / .085) ** 2)
    img = img * (1 - .82 * shade[..., None])

    def mask(pts):
        m = Image.new("L", (w, h))
        ImageDraw.Draw(m).polygon([px(p) for p in pts], fill=255)
        return m

    arr = lambda m, soft=1.2: np.asarray(m.filter(ImageFilter.GaussianBlur(soft)), float)[..., None] / 255
    lay = lambda img, m, col, soft=1.2: img * (1 - arr(m, soft)) + col * arr(m, soft)
    ax = (c["fo"], c["fo"] + c["wb"])
    sill = .215
    top = spline(c["top"])
    body = mask(top + [(c["l"] - .16, .26), (c["l"] - .30, sill + .02), (.34, sill), (.16, .24)])
    arches = Image.new("L", (w, h))
    da = ImageDraw.Draw(arches)
    for a in ax:
        R = c["r"] + .062
        x, y = px((a, c["r"]))
        da.ellipse([x - R * M, y - R * M, x + R * M, y + R * M], fill=255)
    img = lay(img, ImageChops.multiply(arches, body), hexa("#0c0b0b"))
    solid = ImageChops.subtract(body, arches)

    # Paint on a car is mostly what stands around it: sky on the shoulder, land below the crease, light again low down.
    paint = hexa(c["paint"])
    belt = c["glass"][0][0][1]
    crease = belt - .17 + .02 * np.sin(X * 1.2)
    up = np.clip((Y - crease) / .16, 0, 1)
    low = np.clip((crease - Y) / (crease - sill), 0, 1)
    f = np.where(Y > crease, .78 + .30 * up, .46 + .40 * low ** 1.5 + .05 * n2)
    f = f * (1.06 - .20 * np.abs(X / c["l"] - .42)) * (.93 + .14 * n1)
    lit = paint * f[..., None] + 255 * (.30 * np.exp(-((Y - crease - .012) / .012) ** 2) + .16 * np.clip((Y - belt - .30) / .16, 0, 1))[..., None] * np.array([1, .93, .80])
    img = lay(img, solid, lit)

    def line(pts, wide, col, img):
        m = Image.new("L", (w, h))
        ImageDraw.Draw(m).line([px(p) for p in pts], fill=255, width=max(2, int(wide * M)), joint="curve")
        return lay(img, ImageChops.multiply(m, body), col, .8)

    dark = paint * .30
    for k, g in enumerate(c["glass"]):
        rim = mask(g).filter(ImageFilter.MaxFilter(9 if c["trim"] != "chrome" else 11))
        img = lay(img, rim, hexa("#d9d2c0") if c["trim"] == "chrome" else hexa("#171718"))
        sheen = hexa("#1b2429") * (1.0 + .5 * n1[..., None]) + hexa(c["sky"][1]) * (.55 * np.clip(np.sin((X * 1.0 + Y * 1.5) * 5.2 + k) - .35, 0, 1))[..., None]
        img = lay(img, mask(g), sheen)
    d0 = c["doors"]
    for k, x in enumerate(d0):
        front = k == 0
        y1 = belt - .01
        lean = .05 if front else -.02
        cut = [(x + lean, y1), (x, .60), (x, .25)]
        if k == len(d0) - 1:
            cut = [(x + .10, y1), (x + .06, .74), (x - .10, .46), (x - .13, .25)] if x > ax[1] - .55 else cut
        img = line(spline(cut, 6), .016, dark, img)
    for x in c["handles"]:
        img = line([(x - .085, belt - .10), (x + .085, belt - .10)], .030, hexa("#d8d2c4") if c["trim"] == "chrome" else (hexa("#1c1c1e") if c["trim"] == "black" else paint * .62), img)
    img = line([(ax[0] + .40, c["strip"]), (ax[1] - .40, c["strip"])], .030, hexa("#cfc8b6") if c["trim"] == "chrome" else (hexa("#242426") if c["trim"] == "black" else paint * .58), img)
    img = line([(ax[0] + .40, c["strip"] + .016), (ax[1] - .40, c["strip"] + .016)], .007, paint * .5 + 118, img)
    cowl = c["top"][5] if c["top"][5] == c["top"][6] else next(p for p, q in zip(c["top"][3:], c["top"][4:]) if p == q)
    img = line([(cowl[0] + .03, cowl[1] - .035), (.34, c["top"][3][1] - .055)], .008, dark, img)

    # Bumpers and lamps
    b0, b1 = c["bumper"]
    for a, z in ((0.0, 1), (c["l"], -1)):
        bar = [(a, b0 + .03), (a, b1 - .03), (a + z * .03, b1), (ax[0] - .38 if z > 0 else ax[1] + .40, b1), (ax[0] - .37 if z > 0 else ax[1] + .39, b1 - .11 if c["trim"] != "body" else b0 + .02), (a + z * .06, b0)]
        if c["trim"] == "body":
            rub = [(a, b1 - .09), (ax[0] - .37 if z > 0 else ax[1] + .39, b1 - .09)]
            img = line(rub, .050, paint * .66, img)
            img = line([(x, y + .028) for x, y in rub], .008, paint * .6 + 100, img)
            img = line([(a, b1 + .004), (ax[0] - .36 if z > 0 else ax[1] + .38, b1 + .004)], .012, dark, img)
        else:
            col = hexa("#b9b4a8") if c["trim"] == "chrome" else hexa("#3a3a3d")
            img = lay(img, mask(bar), col * (.45 + .95 * np.clip((Y - b0) / (b1 - b0), 0, 1)[..., None] ** 1.5))
    ft = dict(round=[(.075, .57), (.075, .73), (.115, .73), (.115, .57)], square=[(.09, .59), (.09, .75), (.22, .755), (.22, .60)], popup=[(.085, .55), (.085, .62), (.30, .635), (.30, .56)],
              slim=[(.10, .585), (.115, .665), (.40, .715), (.38, .60)], swept=[(.12, .62), (.18, .71), (.62, .84), (.52, .69), (.30, .615)])[c["lamp"]]
    if c["fo"] >= .98:
        ft = [(x, y + .03) for x, y in ft]
    img = lay(img, mask(ft), hexa("#efe3c4") * (.80 + .3 * n2[..., None]))
    amber = [(x * .4 + ft[-2][0] * .6, y) for x, y in ft] if c["lamp"] != "round" else [(.24, .60), (.24, .66), (.38, .665), (.38, .605)]
    img = lay(img, mask(amber), hexa("#d9822e"))
    t0, t1 = c["tail"]
    e = c["l"] - .055
    back = [(e - .22, t0 + .02), (e - .19, t1 - .02), (e - .02, t1), (e + .03, t0)]
    img = lay(img, ImageChops.multiply(mask(back), body), hexa("#a3221c") * (.75 + .6 * np.clip((Y - t0) / (t1 - t0), 0, 1)[..., None]))
    mx, my = c["glass"][0][0]
    ms = Image.new("L", (w, h))
    x, y = px((mx + .10, my + .065))
    ImageDraw.Draw(ms).rounded_rectangle([x - .10 * M, y - .055 * M, x + .07 * M, y + .055 * M], int(.035 * M), fill=255)
    img = lay(img, ms, (paint * .85 if c["trim"] == "body" else hexa("#1c1c1e")) * (.8 + .5 * np.clip((Y - my) / .12, 0, 1)[..., None]))

    # Wheels
    for a in ax:
        rr = np.hypot(X - a, Y - c["r"]) / c["r"]
        th = np.arctan2(Y - c["r"], X - a)
        tyre = hexa("#1a1817") * (1.0 + .9 * np.clip(Y / (2 * c["r"]), 0, 1)[..., None] * (rr > .8)[..., None])
        metal = hexa("#b5b1a6") * (.55 + .55 * np.clip(.5 + .5 * np.sin(th + .9), 0, 1)[..., None])
        if c["hub"] == "spokes":
            gap = (np.cos(th * 8) < -.1) & (rr > .26) & (rr < .56)
        elif c["hub"] == "slots":
            gap = (np.cos(th * 10) < -.2) & (rr > .40) & (rr < .52)
        else:
            gap = (np.cos(th * 5) < -.86) & (rr > .30) & (rr < .52) | (abs(rr - .55) < .015)
        metal = np.where(gap[..., None], hexa("#2a2826"), metal)
        metal = np.where((rr < .13)[..., None], hexa("#8d897f"), metal)
        col = np.where((rr < .64)[..., None], metal, tyre)
        img = np.where((rr < 1)[..., None], col, img)

    im = Image.fromarray(np.clip(img, 0, 255).astype("uint8")).resize((W, H), Image.LANCZOS)
    a = np.asarray(im, float)
    a = .75 * brushed(a, 5) + .25 * brushed(a, 2)
    # Varnish gone brown, darker towards the frame; the light lands on the sitter.
    y, x = np.mgrid[0:H, 0:W]
    v = np.exp(-(((x / W - .5) / .50) ** 4 + ((y / H - .52) / .52) ** 4) * .75)[..., None]
    a = a * (.34 + .74 * v) * np.array([1.04, .97, .82])
    weave = np.sin(x * 2.1) * np.sin(y * 2.1) * 1.6
    stroke = 16 * (noise(W, H, 22, 3) - .5)
    im = Image.fromarray(np.clip(a + (weave + stroke)[..., None], 0, 255).astype("uint8"))
    return im if left else im.transpose(Image.FLIP_LEFT_RIGHT)


# Every other one hangs on the other wall, and they all look at the guest.
sheet = Image.new("RGB", (2048, 1024))
for i, c in enumerate(CARS):
    im = portrait(c, i % 2 == 0)
    sheet.paste(im.resize((512, 512), Image.LANCZOS), (i % 4 * 512, i // 4 * 512))
sheet.save(OUT / "portraits_x.jpg", quality=92)
