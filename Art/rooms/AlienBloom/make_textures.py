"""What grows in Alien Bloom wears, and the ground it stands on. All of it is worked out here.

    petal_c, _n, petal_glow   a petal, base at the bottom: veins that run up it and fork, a line of freckles between each two in the
                              throat, and where light comes through
    skin_c, _n                a stem: fibres along it, pores, and rings where leaves were. Repeats
    strand_c, _n              silt that the tide has just left: ripples that run into one another, pits, casts, chips of shell. Repeats
    nacre_c, _n               the inside of a shell, laid down in thin coats. Repeats

    "Blender 5.0/blender.exe" -b --factory-startup -P Art/rooms/AlienBloom/make_textures.py -- [any of the names]

The rock, the big shell and the jellyfish are drawn by AlienBloom.py itself."""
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


def keep(name, bands, side=N):
    bands = [np.broadcast_to(b, (N, N)) for b in bands]
    if side < N:
        k = N // side
        bands = [b.reshape(side, k, side, k).mean((1, 3)) for b in bands]
    im = bpy.data.images.new(name, side, side)
    flat = np.ones((side, side, 4), "f4")
    for i, band in enumerate(bands):
        flat[..., i] = np.clip(band, 0, 1)
    im.pixels.foreach_set(flat.ravel())
    im.filepath_raw, im.file_format = str(OUT / name), "JPEG"
    im.save()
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


for make in (petal, skin, strand, nacre):
    if wanted(make.__name__):
        make()
        print("[textures]", make.__name__)
