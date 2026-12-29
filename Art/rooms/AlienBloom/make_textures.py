"""What grows in Alien Bloom wears, and the ground it stands on. All of it is worked out here.

    petal_c, _n, petal_glow   a petal, base at the bottom: veins that run up it and fork, a line of freckles between each two in the
                              throat, and where light comes through
    skin_c, _n                a stem: fibres along it, pores, and rings where leaves were. Repeats
    strand_c, _n              silt that the tide has just left: ripples that run into one another, pits, casts, chips of shell. Repeats
    nacre_c, _n               the inside of a shell, laid down in thin coats. Repeats
    column_c, _n              a column of basalt: four faces side by side below, each with the marks of the steps it cooled in, and
                              two tops above. Nothing in it repeats: what wears it says which piece it has
    basalt_c, _n              the same rock, worn round by the tide: fine cracks, bubbles, crusts. Repeats
    leaf_c, _n, leaf_glow     a leaf, base at the bottom: a rib, side veins that arch towards the tip, a net between them, old spots
    jelly                     the canals of a moon jelly, crown at the bottom, hem at the top: eight that fork and eight that do not
    whorl_c, _n               the skin of the big shell: u goes round its mouth, v back up the coil

    "Blender 5.0/blender.exe" -b --factory-startup -P Art/rooms/AlienBloom/make_textures.py -- [any of the names]
"""
import math
import pathlib
import sys

import bpy
import numpy as np

ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = pathlib.Path(__file__).resolve().parents[3] / "Assets/Udurgh/Rooms/AlienBloom/Textures"
N = 1024
wanted = lambda name: not ONLY or name in ONLY
y, x = (np.mgrid[0:N, 0:N] + .5) / N
fx, fy = np.meshgrid(np.fft.fftfreq(N, 1 / N), np.fft.fftfreq(N, 1 / N))
ridge = lambda d, w: np.exp(-(d / w) ** 2)
smooth = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))


def cloud(dice, power, low=1, high=400, stretch=1.0):
    """Noise that repeats. stretch: more than 1 draws it out along y."""
    far = np.maximum(np.hypot(fx, fy * stretch), 1)
    out = np.real(np.fft.ifft2(np.fft.fft2(dice.standard_normal((N, N))) * far ** -power * (far >= low) * (far <= high)))
    return (out - out.mean()) / out.std()


def keep(name, bands, side=N, quality=90):
    bands = [np.broadcast_to(b, (N, N)) for b in bands]
    if side < N:
        k = N // side
        bands = [b.reshape(side, k, side, k).mean((1, 3)) for b in bands]
    im = bpy.data.images.new(name, side, side, alpha=len(bands) == 4)
    flat = np.ones((side, side, 4), "f4")
    for i, band in enumerate(bands):
        flat[..., i] = np.clip(band, 0, 1)
    im.pixels.foreach_set(flat.ravel())
    im.filepath_raw, im.file_format = str(OUT / name), "PNG" if name.endswith("png") else "JPEG"
    im.save(quality=quality)
    bpy.data.images.remove(im)


def relief(name, height, strong, side=N, wrap=True):
    """height is in pixels, more or less."""
    if wrap:
        dx, dy = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / 2, (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / 2
    else:
        dy, dx = np.gradient(height)
    n = np.dstack([-dx * strong, -dy * strong, np.ones_like(x)])
    n = n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5
    keep(name, [n[..., i] for i in range(3)], side)


def petal():
    dice = np.random.default_rng(31)
    s = (x - .5) * 2
    side = np.abs(s)
    bend = .020 * np.sin(y * 9 + 3 * s) + .009 * np.sin(y * 23 + 5 * s + 1) + .010 * cloud(dice, 2.0, 1, 24)
    # The picture is as wide as the petal is, everywhere, so what goes straight up it closes in on the base and the tip.
    veins, tone = np.zeros_like(x), np.zeros_like(x)
    main = ridge(s + bend * .5, .030 * (1.1 - .8 * y))
    for k in range(-6, 7):
        if k == 0:
            continue
        at = np.sign(k) * (abs(k) / 6.6) ** .9
        start = dice.uniform(.0, .05)
        fork = dice.uniform(.30, .62)
        away = .055 * smooth(fork, 1.05, y) * dice.uniform(.8, 1.2)
        wide = .0125 * (1.15 - .75 * y)
        d = s - at * (1 + .05 * np.sin(y * 5 + k)) - bend
        both = np.where(y < fork, ridge(d, wide), np.maximum(ridge(d - away, wide * .72), ridge(d + away, wide * .72)))
        veins = np.maximum(veins, both * smooth(start, start + .05, y) * .82)
    # Between them, threads that cross over, higher up more than lower down.
    step = y * 21 + .9 * np.sin(s * 11 + 2) + 1.1 * cloud(dice, 1.8, 1, 14)
    cross = ridge((step - np.round(step)), .055) * smooth(.12, .5, y) * .22 * (.6 + .4 * np.clip(cloud(dice, 1.5, 2, 30), -1, 1))
    veins = np.clip(np.maximum(np.maximum(main, veins), cross), 0, 1)
    # In rows between the veins, small and close at the base and gone by the middle: the way in, for whatever comes in.
    freckles = np.zeros_like(x)
    for k in np.arange(-5.5, 6, 1):
        at, b = np.sign(k) * (abs(k) / 6.6) ** .9, .07
        while b < .46:
            size = dice.uniform(.006, .015) * (1.25 - b)
            freckles = np.maximum(freckles, smooth(1.25, .55, np.hypot((s - at - bend + dice.uniform(-.035, .035)) / 1.4, (y - b) / dice.uniform(1, 2.2)) / size) * smooth(.47, .20, b) * smooth(1.0, .75, abs(at)))
            b += dice.uniform(.018, .046)
    flesh = .90 + .030 * cloud(dice, .9, 20, 260, 4) + .035 * cloud(dice, 1.8, 1, 10)
    colour = [flesh * (1 - a * veins) * (1 - b * freckles) for a, b in ((.22, .36), (.30, .62), (.16, .34))]
    # Thin at the edge and thick down the middle, so the light comes through there.
    through_ = .16 + .42 * smooth(.45, 1.0, side) * smooth(.05, .4, y) + .30 * smooth(.55, 1, y) + .30 * np.exp(-y * 9)
    glow = np.clip(through_ * (.92 + .06 * cloud(dice, 1.4, 2, 60)) + .62 * veins ** 1.3 * (1 - .45 * y), 0, 1) * (1 - .55 * freckles)
    keep("petal_c.jpg", colour)
    keep("petal_glow.jpg", [glow] * 3)
    relief("petal_n.jpg", veins * 2.6 + .10 * cloud(dice, .8, 30, 200, 4) + 5 * np.cos(s * 6.6 / 1 * np.pi) * .35 * smooth(0, .3, y), .62, wrap=False)


def skin():
    dice = np.random.default_rng(32)
    fibre = cloud(dice, .9, 6, 300, 9)
    broad, crowd = cloud(dice, 1.8, 1, 12, 2), cloud(dice, 1.9, 1, 9)
    pores, lips = np.zeros_like(x), np.zeros_like(x)
    for _ in range(420):
        a, b, w = dice.random(), dice.random(), dice.uniform(.0025, .0055) * dice.choice((1, 1, 1.7))
        if crowd[int(b * N), int(a * N)] < dice.uniform(-.6, 1.4):
            continue
        dx, dy = np.abs(x - a), np.abs(y - b)
        d = np.hypot(np.minimum(dx, 1 - dx), np.minimum(dy, 1 - dy) / 1.9) / w
        pores = np.maximum(pores, smooth(1.0, .45, d))
        lips = np.maximum(lips, ridge(d - 1.15, .38))
    rings = np.zeros_like(x)
    for b in (.13, .41, .60, .87):
        d = y - b - .010 * np.sin(x * 4 * np.pi + b * 40) - .004 * np.sin(x * 14 * np.pi + b * 9)
        rings = np.maximum(rings, ridge(d, .0065))
    tone = .80 + .055 * fibre + .055 * broad - .20 * pores + .06 * lips - .15 * rings
    keep("skin_c.jpg", [tone * (1 + .05 * lips), tone * (1 - .02 * broad), tone * (1 + .03 * broad)])
    relief("skin_n.jpg", fibre * .8 + lips * 2.4 - pores * 2.4 - rings * 5 + broad * 1.5, .55)


def strand():
    dice = np.random.default_rng(33)
    warp = cloud(dice, 2.3, 1, 7)
    phase = y * 20 + .85 * warp + .16 * cloud(dice, 1.6, 3, 30)
    turn = phase - np.floor(phase)
    # Steep on the side away from the sea, long on the other.
    wave = np.where(turn < .68, smooth(0, .68, turn), 1 - smooth(.68, 1, turn))
    worn = smooth(-1.1, .55, cloud(dice, 2.1, 1, 6))
    wave = wave * worn + .5 * (1 - worn)
    grain, broad = cloud(dice, .35, 60, 500), cloud(dice, 1.7, 1, 40)
    height = wave * 15 + broad * 2.0 + grain * .55
    c = [.60 + .26 * (wave - .5) * w + .045 * broad + .040 * grain for w in (1.0, .92, .84)]

    def stamp(a, b, reach):
        """The pixels near a place, with how far they are from it each way, going round the edges."""
        r_ = int(reach * N) + 2
        i, k = np.arange(int(b * N) - r_, int(b * N) + r_), np.arange(int(a * N) - r_, int(a * N) + r_)
        gx, gy = np.meshgrid((k + .5) / N - a, (i + .5) / N - b)
        return np.ix_(i % N, k % N), gx, gy
    # Holes, each with what came out of it beside it, in a coil.
    for _ in range(34):
        a, b, q = dice.random(), dice.random(), dice.uniform(.0045, .0085)
        at, gx, gy = stamp(a, b, q * 4.2)
        hole = smooth(1.1, .5, np.hypot(gx, gy) / q)
        t = np.arctan2(gy - q * 1.6, gx - q * 1.3)
        far = np.hypot(gx - q * 1.3, gy - q * 1.6) / q
        coil = smooth(2.0, 1.5, far) * (.55 + .45 * np.cos(far * 9 - t * 2)) * (1.15 - .4 * far)
        height[at] += coil * 9 - hole * 12
        for i, w in enumerate((.16, .15, .13)):
            c[i][at] += coil * w - hole * .26
    # Grit, and chips of what lived here.
    tones = ((.84, .82, .82), (.76, .62, .70), (.55, .70, .70), (.68, .66, .78), (.26, .25, .32), (.32, .30, .40), (.40, .38, .44), (.80, .74, .64))
    drift = cloud(dice, 1.9, 1, 9) - .5 * smooth(.3, .9, wave)
    for k in range(1500):
        a, b = dice.random(), dice.random()
        if drift[int(b * N), int(a * N)] < dice.uniform(.3, 2.2):
            continue
        q = .0016 + .0075 * dice.random() ** 4
        lie, thin = dice.uniform(0, np.pi), dice.uniform(.5, .95)
        at, gx, gy = stamp(a, b, q * 2.6)
        u, v = gx * np.cos(lie) + gy * np.sin(lie), (gy * np.cos(lie) - gx * np.sin(lie)) / thin
        d = np.hypot(u, v) / q
        body, shade = smooth(1.08, .86, d), smooth(2.0, 1.0, np.hypot(gx + q * .4, gy + q * .4) / q)
        dome = np.sqrt(np.clip(1 - d * d, 0, 1))
        tone = tones[dice.integers(len(tones))]
        lines = 1 + .10 * np.cos(d * 14) * (q > .005)
        height[at] = height[at] * (1 - body * .6) + (dome * q * N * .7 + 5) * body
        for i in range(3):
            c[i][at] = (c[i][at] * (1 - .30 * shade)) * (1 - body) + tone[i] * (.62 + .38 * dome) * lines * body
    keep("strand_c.jpg", c)
    relief("strand_n.jpg", height, .24)


def nacre():
    dice = np.random.default_rng(34)
    at = y * 26 + .8 * cloud(dice, 2.2, 1, 6) + .20 * cloud(dice, 1.6, 4, 40)
    coat = at - np.floor(at)
    coat = np.where(coat < .86, coat / .86, 1 - (coat - .86) / .14)
    fine = np.sin(at * 2 * np.pi * 5 + cloud(dice, 1.8, 1, 20)) * .5 + .5
    hue = cloud(dice, 1.7, 1, 9) * .9 + at * .16
    tint = [.90 + .040 * np.cos(hue * 2.2 + k) for k in (0, 2.1, 4.2)]
    keep("nacre_c.jpg", [t * (.86 + .11 * coat + .035 * fine) for t in tint], 512)
    relief("nacre_n.jpg", coat * 5 + fine * 1.1, .34, 512)


def stamp(a, b, reach):
    """The pixels near a place, with how far they are from it each way, going round the edges."""
    r_ = int(reach * N) + 2
    i, k = np.arange(int(b * N) - r_, int(b * N) + r_), np.arange(int(a * N) - r_, int(a * N) + r_)
    gx, gy = np.meshgrid((k + .5) / N - a, (i + .5) / N - b)
    return np.ix_(i % N, k % N), gx, gy


def pitted(dice, height, tone, many, where=None):
    """Bubbles that were in the rock when it set: some still have the light on their far lip."""
    for _ in range(many):
        a, b = dice.random(), dice.random()
        if where is not None and where[int(b * N), int(a * N)] < dice.uniform(-.4, 1.6):
            continue
        q = .0010 + .0052 * dice.random() ** 3.5
        at, gx, gy = stamp(a, b, q * 2.2)
        lie, thin = dice.uniform(0, np.pi), dice.uniform(.55, 1)
        d = np.hypot(gx * np.cos(lie) + gy * np.sin(lie), (gy * np.cos(lie) - gx * np.sin(lie)) / thin) / q
        hole = smooth(1.05, .6, d)
        height[at] -= hole * q * N * .8
        tone[at] = tone[at] * (1 - .55 * hole * (.65 - .35 * np.clip(gy / q, -1, 1))) + .10 * ridge(d - 1.15, .22) * (gy < 0)


def splits(dice, cells, wide, bent=.012):
    """How near each place is to a crack between cells, wide in pixels or so. The cracks stop and start."""
    wx, wy = cloud(dice, 1.7, 1, 60) * bent, cloud(dice, 1.7, 1, 60) * bent
    first, second = np.full_like(x, 9.0), np.full_like(x, 9.0)
    jx, jy = dice.random((2, cells, cells))
    gx, gy = (x + wx) * cells, (y + wy) * cells
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            cx, cy = np.floor(gx) + ox, np.floor(gy) + oy
            k = (cy.astype(int) % cells, cx.astype(int) % cells)
            d = np.hypot(cx + jx[k] - gx, cy + jy[k] - gy)
            second = np.where(d < first, first, np.minimum(second, d))
            first = np.minimum(first, d)
    return (second - first) * N / cells / wide


def crusts(dice, c, many, sizes):
    """Lichen, or what does for it here: rings of a paler stuff, eaten out in the middle and ragged at the edge."""
    rag = cloud(dice, 1.0, 6, 200)
    for _ in range(many):
        a, b, q = dice.random(), dice.random(), dice.uniform(*sizes)
        at, gx, gy = stamp(a, b, q * 1.6)
        d = np.hypot(gx, gy) / q + .16 * rag[at]
        on = smooth(1.05, .85, d) * (.35 + .65 * smooth(.25, .8, d)) * dice.uniform(.35, .8)
        tint = ((.92, .90, .80), (.86, .92, .90), (.94, .84, .88))[dice.integers(3)]
        for i in range(3):
            c[i][at] = c[i][at] * (1 - on) + tint[i] * (.86 + .10 * rag[at]) * on


def column():
    dice = np.random.default_rng(35)
    grain, fine, broad = cloud(dice, .5, 40, 500), cloud(dice, 1.0, 12, 200), cloud(dice, 1.8, 1, 24)
    height, tone = grain * .5 + broad * 1.6, .60 + .030 * grain + .035 * fine + .045 * broad
    p, q, side = (x * 4) % 1, y * 2, np.floor(x * 4).astype(int)
    faces = y < .5
    for k in range(4):
        # It cooled downwards a hand at a time, and each step left a band: smooth where it began, torn where it stopped.
        edges = [0.0]
        while edges[-1] < 1:
            edges.append(edges[-1] + dice.uniform(.040, .095))
        slope = dice.uniform(-.018, .018)
        at = q + slope * (p - .5) + .0045 * fine + .006 * broad + .010 * np.sin(p * 5 + k)
        band = np.clip(np.searchsorted(edges, at) - 1, 0, len(edges) - 2)
        lo, hi = np.array(edges)[band], np.array(edges)[band + 1]
        t = np.clip((at - lo) / (hi - lo), 0, 1)
        own = dice.uniform(-1, 1, len(edges))[band]
        # Lines like those of a feather, from the middle of a band out.
        plume = np.sin((p - .5 - own * .3) * (90 + 30 * own) + t * 5 * np.sign(p - .5 - own * .3) + fine * 1.3)
        h = smooth(0, .72, t) * 3.4 - smooth(.80, 1, t) * 3.4 + own * 1.1 + plume * smooth(.45, .95, t) * .7
        c = .035 * own + .055 * (smooth(0, .5, t) - .5) - .13 * ridge(t - .97, .055) + .030 * plume * smooth(.45, .95, t) + .07 * ridge(t - .80, .07)
        on = faces & (side == k)
        height[on] += h[on]
        tone[on] += c[on]
        # A long crack or two.
        for _ in range(3):
            a0, b0, long = dice.uniform(.15, .85), dice.uniform(0, .7), dice.uniform(.15, .45)
            line = p - a0 - .05 * np.sin(q * 9 + k) - .030 * broad - .010 * fine
            crack = ridge(line, .009) * smooth(b0, b0 + .06, q) * smooth(b0 + long, b0 + long - .10, q)
            height[on] -= (crack * 5)[on]
            tone[on] -= (crack * .26)[on]
    # The corners are knocked about and pale. Where one drum stands on the next there is a joint, and its lips have spalled.
    arris = np.minimum(p, 1 - p)
    bite = .030 + .022 * cloud(dice, 1.5, 3, 60) + .010 * fine
    worn = smooth(0, .018, bite - arris) * faces
    lip = np.minimum(q, 1 - q)
    gone = smooth(0, .010, .012 + .011 * cloud(dice, 1.4, 4, 80) - lip) * faces
    tone += worn * (.085 + .020 * grain) - ridge(arris - bite, .008) * faces * .07 - gone * .20 + ridge(lip - .030, .010) * faces * .05
    height -= worn * 3.5 + gone * 7
    # The tops: a shallow dish, feathered from where the crack began, with salt where the last of the water stood.
    u, v = (x * 2) % 1 - .5, (y - .5) * 2 - .5
    top, left = ~faces, x < .5
    ox, oy = np.where(left, .09, -.12), np.where(left, -.06, .05)
    far, way = np.hypot(u - ox, v - oy), np.arctan2(v - oy, u - ox)
    feather = np.sin(way * 46 + 5 * broad + 2 * fine) * smooth(.03, .12, far) * smooth(.60, .2, far)
    rings = np.sin(far * 62 + 1.8 * broad)
    stand = far + .055 * cloud(dice, 1.9, 2, 20) + .010 * fine
    salt = ridge(stand - .23, .013) + .6 * ridge(stand - .27, .009) + .35 * ridge(stand - .17, .02)
    split = np.clip(1.4 - splits(dice, 7, 2.6), 0, 1) * np.clip(cloud(dice, 1.5, 1, 9) * .9 + .1, 0, 1)
    tone += top * (.034 * feather + .020 * rings - .10 * smooth(.24, .12, stand) + .075 * salt * (.6 + .25 * grain) - .30 * split)
    height += top * (feather * .9 + rings * .5 - split * 6 + far * 22)
    pitted(dice, height, tone, 1500, cloud(dice, 1.7, 1, 12))
    streak = cloud(dice, 1.3, 2, 120, .12) * faces
    tone = tone * (1 + .06 * streak)
    c = [tone * (1 + .03 * broad), tone.copy(), tone * (1.03 - .03 * broad)]
    crusts(dice, c, 46, (.006, .030))
    keep("column_c.jpg", [np.clip(b * 1.12, .05, 1) for b in c])
    relief("column_n.jpg", height, .30)


def rock():
    dice = np.random.default_rng(36)
    broad, fine, grain = cloud(dice, 1.8, 1, 60), cloud(dice, 1.0, 12, 220), cloud(dice, .5, 50, 500)
    here = np.clip(cloud(dice, 1.6, 1, 7) * .8 + .30, 0, 1)
    d = splits(dice, 5, 2.4, .016)
    # A crack: dark in it, worn pale along it.
    crack, lip = np.clip(1.3 - d, 0, 1) * here, ridge(d - 3.2, 1.6) * here
    small = np.clip(1.2 - splits(dice, 13, 1.7, .010), 0, 1) * np.clip(cloud(dice, 1.6, 1, 8) * 1.1 - .35, 0, 1)
    # Where a skin of it has come away.
    skin_ = smooth(.55, .62, cloud(dice, 2.0, 1, 40))
    rim = np.hypot(*np.gradient(skin_)) * 9
    height = broad * 3.4 + fine * .8 + grain * .45 - crack * 8 - small * 4 - skin_ * 3.5 + lip * .8
    tone = .625 + .070 * cloud(dice, 2.2, 1, 6) + .055 * broad + .040 * fine + .035 * grain - .36 * crack - .22 * small + .075 * lip - .055 * skin_ + .10 * np.clip(rim, 0, 1)
    pitted(dice, height, tone, 2600, cloud(dice, 1.7, 1, 9))
    warm = np.clip(.5 + .25 * cloud(dice, 1.8, 1, 20), 0, 1)
    c = [tone * (.95 + .10 * warm), tone * .98, tone * (1.06 - .10 * warm)]
    crusts(dice, c, 34, (.008, .036))
    keep("basalt_c.jpg", [np.clip(b, .06, 1) for b in c])
    relief("basalt_n.jpg", height, .30)


def leaf():
    dice = np.random.default_rng(37)
    s = (x - .5) * 2
    side = np.abs(s)
    wander = .010 * cloud(dice, 1.9, 1, 20)
    main = ridge(s + .012 * np.sin(y * 8) + wander * .6, .050 * (1.15 - .95 * y))
    veins, near = np.zeros_like(x), np.full_like(x, 9.0)
    for half in (-1, 1):
        b, k = -.10 + .02 * half, 0
        while b < .98:
            # Out from the rib, and over towards the tip as they near the edge.
            line = y - b - .115 * side ** 1.15 - .10 * side ** 3 - wander - .006 * np.sin(side * 9 + k)
            d = np.where(s * half >= 0, np.abs(line), 9.0)
            veins = np.maximum(veins, ridge(d, .0060 * (1.35 - .75 * side)) * smooth(1.0, .86, side) * .80)
            near = np.minimum(near, d)
            b, k = b + dice.uniform(.062, .088) * (1.1 - .35 * max(0, b)), k + 1
    mesh_ = np.clip(1.25 - splits(dice, 30, 1.5, .004), 0, 1) * smooth(.004, .014, near) * .34
    net = np.clip(np.maximum(np.maximum(main, veins), mesh_), 0, 1)
    quilt = smooth(0, .030, near)  # it stands up between its veins
    broad, fine = cloud(dice, 1.8, 1, 14), cloud(dice, .9, 12, 260, 3)
    tone = .80 + .050 * quilt + .040 * broad + .026 * fine + .15 * main + .09 * veins + .05 * mesh_
    c = [tone * (1 - .02 * broad), tone, tone * (1 - .01 * broad)]
    height = main * 5 - veins * 2.4 + quilt * 3.2 - mesh_ * 1.6 + fine * .25
    glow = np.clip(.10 + .60 * main * (1 - .5 * y) + .62 * veins + .30 * mesh_ + .16 * smooth(.75, 1, side), 0, 1)
    # It has been out in the weather: spots with a pale ring, and an edge that has begun to go.
    for _ in range(30):
        a, b = .5 + .5 * np.sign(dice.random() - .5) * dice.random() ** .6, dice.uniform(.18, .96)
        at, gx, gy = stamp(a % 1, b, .05)
        w = .0022 + .0085 * dice.random() ** 3
        d = np.hypot(gx, gy * .8) / w + .12 * fine[at]
        spot, ring_ = smooth(1.05, .8, d), ridge(d - 1.35, .28)
        for i, k in enumerate((.52, .40, .34)):
            c[i][at] = c[i][at] * (1 - .62 * spot) + k * .62 * spot + .06 * ring_
        glow[at] *= 1 - .8 * spot
        height[at] -= spot * 2
    dry = smooth(.93, 1.04, side + .045 * cloud(dice, 1.5, 2, 60) + .10 * smooth(.85, 1, y))
    for i, k in enumerate((.86, .66, .52)):
        c[i] = c[i] * (1 - .55 * dry) + k * .55 * dry
    glow *= 1 - .5 * dry
    keep("leaf_c.jpg", c)
    keep("leaf_glow.jpg", [glow] * 3, 512)
    relief("leaf_n.jpg", height, .50, wrap=False)


def jelly():
    dice = np.random.default_rng(38)
    body = np.zeros_like(x)

    def line(a, b, c, d, wide, strong):
        """One piece of a canal, from (a, b) to (c, d)."""
        at, gx, gy = stamp((a + c) / 2, (b + d) / 2, max(abs(c - a), abs(d - b)) / 2 + wide * 3)
        ux, uy = c - a, d - b
        t = np.clip(((gx + ux / 2) * ux + (gy + uy / 2) * uy) / (ux * ux + uy * uy), 0, 1)
        body[at] = np.maximum(body[at], ridge(np.hypot(gx + ux / 2 - t * ux, gy + uy / 2 - t * uy), wide) * strong)

    def grow(a, b, lean, wide, room, deep):
        """Up towards the hem, forking, each fork with half the room."""
        stop = min(.955, b + dice.uniform(.11, .19))
        while b < stop:
            c, d = a + lean * .012 + dice.uniform(-.0022, .0022), b + .016
            line(a % 1, b, a % 1 + c - a, d, wide, .50 + .30 * wide / .0036)
            a, b = c, d
        if b < .94:
            fork = room * .5
            for way in (-1, 1) if deep < 5 else (0,):
                grow(a, b, way * fork * 15 if deep < 5 else 0, max(.0014, wide * .78), fork, deep + 1)

    for k in range(8):
        grow((k + .5) / 8, .17, 0, .0040, .036, 0)
        a, b = k / 8, .17
        while b < .95:
            c = a + dice.uniform(-.0014, .0014)
            line(a % 1, b, a % 1 + c - a, b + .02, .0030, .72)
            a, b = c, b + .02
    ring_ = ridge(y - .950 - .004 * np.sin(x * 16 * np.pi), .0065) * .85
    fringe = np.clip(np.cos(x * 2 * np.pi * 128) * 1.4 - .2, 0, 1) * smooth(.958, .972, y) * .55
    crown = ridge(y - .165 - .02 * np.cos(x * 8 * np.pi), .012) * .45
    milk = .10 + .05 * cloud(dice, 1.6, 2, 60) + .10 * smooth(.6, 1, y)
    for _ in range(420):
        a, b, w = dice.random(), dice.random() ** .7 * .8 + .12, dice.uniform(.0010, .0030)
        at, gx, gy = stamp(a, b, w * 3)
        body[at] = np.maximum(body[at], ridge(np.hypot(gx * 2, gy), w) * .5)
    body = np.clip(np.maximum.reduce([body, ring_, fringe, crown]) + milk * (1 - body), 0, 1)
    keep("jelly.png", [np.full_like(x, .96)] * 3 + [body * .72])


def whorl():
    dice = np.random.default_rng(3)
    end = 1 - math.exp(-.40 * 2 * math.pi * 1.55)  # COIL, in AlienBloom.py
    t = -np.log(1 - y * end) / .40
    b = x + .004 * cloud(dice, 1.8, 1, 60)
    zig = lambda q: np.abs((q % 1) * 2 - 1) * 2 - 1
    wave = np.sin(t * 11 + 1.5 * np.sin(b * 4 * np.pi) + 1.3 * zig(b * 6 + .15 * np.sin(t * 5)) + .8 * zig(b * 17 + t * .7) + .25 * cloud(dice, 1.6, 2, 60))
    top = np.clip((.5 - np.abs(x - .5)) * 6 - .75 + .25 * cloud(dice, 1.7, 2, 50), 0, 1)
    stripe = np.clip((wave - .05) * 7, 0, 1) * top
    lines = np.sin(t * 150 + 3 * cloud(dice, 1.8, 1, 20)) * .5 + .5
    swell = np.sin(t * 17 + cloud(dice, 1.8, 1, 8) * .5)
    cream, plum = np.array([1.0, .945, .91]), np.array([.50, .13, .44])
    deep_ = np.clip(wave * .5 + .5, 0, 1)[..., None] * stripe[..., None]
    skin_ = (cream + (np.array([.80, .42, .62]) - cream) * np.clip((wave + .25) * 1.6, 0, 1)[..., None] * top[..., None] * .45)
    skin_ = skin_ + (plum * (1.25 - .45 * deep_) - skin_) * stripe[..., None] * .94
    skin_ = np.clip(skin_ * (.93 + .07 * lines[..., None]) * (1 + .02 * cloud(dice, 1.2, 4, 200)[..., None]), 0, 1)
    dy, dx = np.gradient(-(lines * .35 + swell * 3.2 + stripe * .25))
    skin_n = np.dstack([dx, dy, np.ones_like(x)])
    skin_n = skin_n / np.linalg.norm(skin_n, axis=2, keepdims=True) * .5 + .5
    keep("whorl_c.jpg", [skin_[..., i] for i in range(3)])
    keep("whorl_n.jpg", [skin_n[..., i] for i in range(3)])


for make in (petal, skin, strand, nacre, column, rock, leaf, jelly, whorl):
    if wanted(make.__name__):
        make()
        print("[textures]", make.__name__)
