"""What the doorstep is painted, covered and glazed with. Writes Assets/Udurgh/Rooms/Doorstep/Textures.

    uv run --with numpy --with pillow Art/rooms/Doorstep/make_textures.py            all of them
    uv run --with numpy --with pillow Art/rooms/Doorstep/make_textures.py views      or some, by name

All of it is arithmetic. The room is lit by its own colours, which a normal map does nothing to, so whatever is deep in
these is dark in the picture too."""
import math
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

REPO = pathlib.Path(__file__).resolve().parents[3]
OUT = REPO / "Assets/Udurgh/Rooms/Doorstep/Textures"
dice = np.random.default_rng(1105)


def cloud(h, w, power, low=1, high=9999, stretch=(1, 1)):
    """Noise that repeats. stretch: how many times finer it is across than along."""
    fx, fy = np.meshgrid(np.fft.fftfreq(w, 1 / w) * stretch[0], np.fft.fftfreq(h, 1 / h) * stretch[1])
    far = np.maximum(np.hypot(fx, fy), 1)
    out = np.real(np.fft.ifft2(np.fft.fft2(dice.standard_normal((h, w))) * far ** -power * (far >= low) * (far <= high)))
    return (out - out.mean()) / out.std()


def keep(name, a, quality=88):
    if a.ndim == 2:
        a = np.dstack([a] * 3)
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(OUT / name, quality=quality)
    print(name, a.shape[1], a.shape[0], "mean", a.reshape(-1, 3).mean(axis=0).round(2))


def bumps(height, k):
    """A normal map, green up, of a height that repeats. Row 0 is the top of the picture."""
    dx = (np.roll(height, 1, 1) - np.roll(height, -1, 1)) * k
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * k
    n = np.dstack([dx, dy, np.ones_like(dx)])
    return n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5


def hexed(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def soft(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def grid(n, m=None):
    y, x = np.mgrid[0:m or n, 0:n]
    return (x + .5) / n, (y + .5) / (m or n)


def scratches(n, count, long, dark=1.0, wide=1):
    """Fine lines, every way, that go on over the edge of the picture."""
    k = 2
    im = Image.new("L", (n * k, n * k), 0)
    d = ImageDraw.Draw(im)
    for _ in range(count):
        x, y, a, q = dice.uniform(0, n * k), dice.uniform(0, n * k), dice.uniform(0, math.tau), dice.exponential(long) * k
        dx, dy = math.cos(a) * q, math.sin(a) * q
        for ox in (-n * k, 0, n * k):
            for oy in (-n * k, 0, n * k):
                d.line([x + ox, y + oy, x + dx + ox, y + dy + oy], fill=int(255 * dark * dice.uniform(.3, 1)), width=wide)
    return np.asarray(im.resize((n, n), Image.LANCZOS), np.float32) / 255


def veneer():
    """Walnut, half a metre of it, with the grain along the picture: figure, growth lines and the pores that are open in it."""
    n = 1024
    u, v = grid(n)
    bend = .030 * cloud(n, n, 2.6, 1, 6, (4, 1)) + .006 * cloud(n, n, 1.6, 4, 40, (6, 1))
    w = v + bend
    lines = 0
    for f, k in ((9, .5), (23, .30), (61, .2)):
        t = (w * f + .12 * cloud(n, n, 2, 1, 8, (6, 1))) % 1
        lines = lines + k * (t ** 1.8 - .36)                    # pale after the winter, and darker to the end of the year
    fine = cloud(n, n, .55, 30, 480, (26, 1))
    pores = np.clip(cloud(n, n, .25, 60, 512, (16, 1)) - 1.55, 0, 1.6) / 1.6
    pores *= .55 + .45 * soft(-.6, .9, cloud(n, n, 1.8, 2, 12, (4, 1)))
    sheen = cloud(n, n, 1.8, 2, 14, (.6, 1.4))                  # figure across the grain, where it was cut near the root
    tone = .78 - .30 * lines + .030 * fine + .014 * sheen - .34 * pores
    red = soft(.45, .95, tone)
    low, high = hexed("#6d4630"), hexed("#e0b083")
    keep("walnut_c.jpg", low + (high - low) * red[..., None] * 1.0, 90)
    keep("walnut_n.jpg", bumps(-.9 * pores + .05 * fine, .8), 88)


def brass():
    """Brass that is wiped, but not everywhere: brown where the cloth does not reach, and scratched by keys."""
    n = 1024
    old = cloud(n, n, 1.9, 1, 40)
    cast = cloud(n, n, .9, 40, 400)
    marks = scratches(n, 900, 60, .8) + scratches(n, 120, 200, 1.0)
    spots = np.clip(cloud(n, n, 1.0, 12, 160) - 2.9, 0, 1.2)
    tone = .885 + .022 * old + .010 * cast - .055 * marks - .16 * spots
    brown = np.clip(.5 - .33 * old, 0, 1)[..., None] * .16 + spots[..., None] * .5
    a = tone[..., None] * (1 - brown * (1 - hexed("#c98f58")))
    keep("brass_c.jpg", a, 88)
    keep("brass_n.jpg", bumps(.10 * cast - .55 * marks - .8 * spots + .8 * old, .40), 86)


def coat():
    """Gloss paint, brushed on along the picture, with what settled in it before it was dry."""
    n = 1024
    brush = cloud(n, n, 1.1, 3, 420, (16, 1))
    old = cloud(n, n, 1.9, 1, 14, (2, 1))
    x, y = (q * n for q in grid(n))
    nibs = np.zeros((n, n))
    for cx, cy, q in zip(dice.uniform(0, n, 46), dice.uniform(0, n, 46), dice.uniform(1.4, 3.0, 46)):
        d = np.hypot((x - cx + n / 2) % n - n / 2, (y - cy + n / 2) % n - n / 2)
        nibs = np.maximum(nibs, np.exp(-(d / q) ** 2))
    marks = scratches(n, 90, 34, .8)
    keep("coat_c.jpg", .905 + .012 * brush + .020 * old - .10 * nibs + .035 * marks, 88)
    keep("coat_n.jpg", bumps(brush * .24 + old * 2.6 + nibs * 2.0 - marks * .5, .40), 86)


def render():
    """Lime plaster, put on by hand: the float went round, left its edge here and there, and the sand shows."""
    n = 1024
    x, y = grid(n)
    high = np.zeros((n, n))
    for _ in range(150):
        cx, cy, turn, rad = dice.uniform(0, 1), dice.uniform(0, 1), dice.uniform(0, math.tau), dice.uniform(.10, .26)
        dx, dy = (x - cx + .5) % 1 - .5, (y - cy + .5) % 1 - .5
        d, a = np.hypot(dx, dy), (np.arctan2(dy, dx) - turn + math.pi) % math.tau - math.pi
        sweep = soft(1.1, .35, np.abs(a))
        inside = soft(rad + .004, rad - .010, d) * soft(rad - .10, rad - .03, d)
        high += sweep * inside * dice.uniform(.25, 1.0)
    high = (high - high.mean()) / high.std()
    slow, sand = cloud(n, n, 2.2, 1, 18), cloud(n, n, .5, 90, 512)
    pits = np.clip(cloud(n, n, .7, 40, 260) - 2.5, 0, 1.5)
    tone = .855 + .013 * high + .015 * slow + .012 * sand - .13 * pits
    warm = np.dstack([tone, tone * (.992 + .004 * slow), tone * (.972 + .010 * slow)])
    keep("render_c.jpg", warm, 88)
    keep("render_n.jpg", bumps(high * 1.5 + slow * 3.0 + sand * .20 - pits * 1.5, .34), 88)


def plush():
    """Velvet: a nap too short to see one hair of, that somebody's hand has been over."""
    n = 512
    nap = cloud(n, n, .35, 50, 256, (1.6, 1))
    hand = cloud(n, n, 1.7, 2, 26, (2.4, 1))
    tone = .80 + .045 * nap + .030 * hand
    keep("nap_c.jpg", tone, 88)
    keep("nap_n.jpg", bumps(nap * .30 + hand * .9, .45), 86)


def knit():
    """Stocking stitch, four by four: every stitch is a V that stands on the one below. It is two-ply, and hairy."""
    n = 512
    y, x = (np.mgrid[0:n, 0:n] + .5) / n * 4
    high, ply = np.zeros((n, n)), np.zeros((n, n))
    for down in (-1, 0, 1):
        for s in (-1, 1):
            u, v = (x % 1) - .5, ((4 - y) % 1) - down
            a, b = np.array((s * .06, -.10)), np.array((s * .33, 1.02))
            t = np.clip(((u - a[0]) * (b - a)[0] + (v - a[1]) * (b - a)[1]) / ((b - a) @ (b - a)), 0, 1)
            dx, dy = u - a[0] - t * (b - a)[0], v - a[1] - t * (b - a)[1]
            d = np.hypot(dx, dy)
            h = np.sqrt(np.clip(1 - (d / .215) ** 2, 0, 1)) * (.72 + .28 * np.sin(np.pi * np.clip(t, 0, 1)))
            twist = np.abs(((t * 3.0 + s * dx * 3.2) % 1) - .5) * 2
            ply = np.where(h > high, twist, ply)
            high = np.maximum(high, h)
    hairs = cloud(n, n, .5, 24, 256)
    keep("knit_c.jpg", .34 + .54 * high ** .9 + .09 * (ply - .5) * (high > .1) + .035 * hairs, 90)
    keep("knit_n.jpg", bumps(high * 9 + ply * 1.2 + hairs * .3, .34), 88)


def ply():
    """Cord, once round and as far along: three strands of silk, twisted."""
    n = 256
    x, y = grid(n)
    t = ((3 * x + 3 * y) % 1) - .5
    high = np.sqrt(np.clip(1 - (t / .54) ** 2, 0, 1))
    thread = np.cos(math.tau * (24 * x - 12 * y))
    keep("cord_c.jpg", .30 + .60 * high ** 1.1 + .035 * thread + .02 * cloud(n, n, .6, 12, 110), 90)
    keep("cord_n.jpg", bumps(high * 5 + .2 * thread, .5), 88)


def coir():
    """The top of a coir mat: the cut ends of coconut hair, that has been trodden every way."""
    n, k = 1024, 2
    m = n * k
    tone, high = np.full((m, m), .36, np.float32), np.zeros((m, m), np.float32)
    lean = cloud(m // 8, m // 8, 1.9, 1, 9)
    count = 62000
    order = np.linspace(0, 1, count)
    px, py = dice.uniform(0, m, count), dice.uniform(0, m, count)
    lx, ly = (px // 8).astype(int) % (m // 8), (py // 8).astype(int) % (m // 8)
    turn = lean[ly, lx] * 1.6 + dice.normal(0, .8, count)
    long = dice.uniform(9, 30, count) * k / 2
    shade = .52 + .32 * order + dice.normal(0, .075, count)
    steps = 30
    t = np.linspace(0, 1, steps)[None, :]
    for few in np.array_split(np.arange(count), 60):
        for off in (-1, 0, 1, 2):
            c, s = np.cos(turn[few])[:, None], np.sin(turn[few])[:, None]
            x = px[few][:, None] + c * long[few][:, None] * t - s * off
            y = py[few][:, None] + s * long[few][:, None] * t + c * off
            ix, iy = np.floor(x).astype(int) % m, np.floor(y).astype(int) % m
            lit = shade[few][:, None] * (.72 + .36 * t) * (1.05 if off in (0, 1) else .80)
            tone[iy, ix] = lit
            high[iy, ix] = order[few][:, None] * 1.5 + t * .8 + (.4 if off in (0, 1) else 0)
    small = lambda a: a.reshape(n, k, n, k).mean(axis=(1, 3))
    tone, high = small(tone), small(high)
    tone = tone * (1 + .05 * cloud(n, n, 1.7, 2, 14))
    keep("coir_c.jpg", np.dstack([tone * 1.04, tone, tone * .93]), 88)
    keep("coir_n.jpg", bumps(high, .85), 86)


def felt():
    """Fur felt, brushed one way."""
    n = 512
    hairs = np.clip(scratches(n, 9000, 11, .8), 0, 1)
    slow = cloud(n, n, 1.7, 2, 20)
    keep("felt_c.jpg", .76 + .16 * hairs + .028 * slow + .020 * cloud(n, n, .4, 60, 256), 88)
    keep("felt_n.jpg", bumps(hairs * .8 + slow * .6, .45), 86)


def glasses():
    """Two sorts of glass with a lit hall behind it. Reeds run up the picture, eight of them; the other was rolled on a hammered bed."""
    n = 512
    x, y = grid(n)
    t = (x * 8 + .02 * cloud(n, n, 2, 1, 4)) % 1
    lens = .5 - .5 * np.cos(math.tau * t)
    line = np.exp(-(((t + .5) % 1 - .5) / .045) ** 2)
    glint = np.exp(-((t - .30) / .070) ** 2)
    drawn = cloud(n, n, 1.4, 1, 60, (1, 12))
    keep("reeded_c.jpg", .800 + .10 * lens + .06 * glint - .13 * line + .014 * drawn, 90)
    keep("reeded_n.jpg", bumps(np.sin(math.pi * t) * 12, .5), 88)
    spots = 520
    px, py = dice.uniform(0, 1, spots), dice.uniform(0, 1, spots)
    first, second = np.full((n, n), 9.0), np.full((n, n), 9.0)
    where = np.zeros((n, n, 2))
    for a, b in zip(px, py):
        dx, dy = (x - a + .5) % 1 - .5, (y - b + .5) % 1 - .5
        d = np.hypot(dx, dy)
        near = d < first
        second = np.where(near, first, np.minimum(second, d))
        where = np.where(near[..., None], np.dstack([dx, dy]), where)
        first = np.where(near, d, first)
    edge = second - first
    high = soft(0, .022, edge)
    lit = np.clip(-(where[..., 0] * .5 + where[..., 1]) / .03, -1, 1)
    keep("hammered_c.jpg", .845 + .055 * high - .02 + .055 * lit * high + .014 * cloud(n, n, 1.6, 2, 30), 90)
    keep("hammered_n.jpg", bumps(np.sqrt(np.clip(edge, 0, .03) / .03) * 5, .5), 88)


def leaf():
    """One leaf of an aspidistra, its stalk at the bottom: the ribs run up it side by side and meet at the tip."""
    n, m = 256, 512
    x, y = np.meshgrid((np.arange(n) + .5) / n, (np.arange(m) + .5) / m)
    a = np.abs(x - .5) * 2
    ribs = np.cos(math.tau * a * 7) * .5 + .5
    between = np.cos(math.tau * a * 28) * .5 + .5
    old = cloud(m, n, 1.7, 2, 40, (1, .4))
    middle = np.exp(-(a / .045) ** 2)
    tone = .74 - .10 * ribs ** 6 + .020 * between + .045 * old + .16 * middle
    edge = soft(.90, 1.0, a) * .14 + soft(.10, .0, y) * soft(-.5, 1.2, old) * .24        # it is dry at the tip, and brown there
    keep("leaf_c.jpg", np.dstack([tone + edge * .55, tone + edge * .05, tone * .92 - edge * .4]), 90)
    keep("leaf_n.jpg", bumps(-ribs ** 5 * 1.6 + middle * -2.5 + between * .3, .6), 88)


def firs(d, line, w, seed, tall, every, tone, k=1):
    """Firs on the top of a hill, too far off to be more than their outline."""
    own = np.random.default_rng(seed)
    x = 0
    while x < w:
        h = tall * own.uniform(.5, 1.15)
        y = line(x)
        n = 5
        for j in range(n):
            half = h * .20 * (1 - j / n) * own.uniform(.85, 1.15) + .8
            top = y - h * (j + 1.7) / (n + .7)
            low = y - h * j / (n + .7) + 2
            d.polygon([(x - half, low), (x + half, low), (x, top)], fill=tone)
        x += every * own.uniform(.45, 1.9)


def evening(w, h):
    """What is behind whoever arrives: the last of the day over somebody's hills, through glass that was poured."""
    k = 2
    W, H = w * k, h * k
    x, y = grid(W, H)
    v = 1 - y
    stops = [(.0, "#ffbe72"), (.16, "#ffb163"), (.30, "#f6945f"), (.44, "#dd7a70"), (.57, "#b96f86"), (.76, "#6d5f8e"), (1.0, "#364480")]
    sky = np.dstack([np.interp(v, [s[0] for s in stops], [hexed(s[1])[c] for s in stops]) for c in range(3)])
    sx, sy = .665, .235
    d = np.hypot((x - sx) * w / h, v - sy)
    sky += (hexed("#ffe2a0") - sky) * (np.exp(-(d / .20) ** 1.5) * .62)[..., None]
    band = np.zeros((H, W))
    for cy, thick, seed in ((.40, .022, 0), (.47, .016, 1), (.555, .024, 2), (.66, .018, 3), (.335, .010, 4), (.80, .026, 5)):
        puff = cloud(H // 4, W // 4, 1.7, 1, 60, (7, 1))
        puff = np.asarray(Image.fromarray(puff.astype(np.float32)).resize((W, H), Image.BICUBIC))
        where = np.exp(-((v - cy - .012 * np.sin(x * 5 + seed * 2)) / thick) ** 2)
        band = np.maximum(band, where * soft(-.2, 1.7, puff + .6 * np.sin(x * 4 + seed * 1.9)))
    under = np.clip(np.roll(band, -5 * k, 0) - band, -1, 1)
    c = hexed("#ffb27a") * soft(.85, .30, v)[..., None] + hexed("#a8789a") * (1 - soft(.85, .30, v))[..., None]
    sky += (c - sky) * (band * .72)[..., None]
    sky += (under * .10)[..., None] * np.array((1.0, .55, .35))
    im = Image.fromarray((np.clip(sky, 0, 1) * 255).astype(np.uint8))
    dr = ImageDraw.Draw(im)
    sun = (sx * W, (1 - sy) * H, .043 * H)
    glow = Image.new("L", im.size, 0)
    ImageDraw.Draw(glow).ellipse([sun[0] - sun[2], sun[1] - sun[2], sun[0] + sun[2], sun[1] + sun[2]], fill=255)
    im.paste(Image.new("RGB", im.size, "#fff0bf"), (0, 0), glow.filter(ImageFilter.GaussianBlur(3 * k)))
    # Four hills, each a step nearer and darker than the last.
    wave = lambda base, parts: (lambda q: H * (1 - base) - sum(a * H * math.sin(q / W * f + p) for a, f, p in parts))
    hills = [(wave(.215, ((.020, 5.0, .4), (.010, 13, 1.0))), "#b0717a", None), (wave(.170, ((.026, 4.2, 2.3), (.007, 16, 0))), "#87596f", (15, 9)),
             (wave(.120, ((.022, 5.4, 4.4), (.006, 14, 2))), "#584763", (27, 15)), (wave(.058, ((.026, 4.4, 1.0), (.005, 21, 1))), "#2f3049", (62, 40))]
    for i, (line, tone, trees) in enumerate(hills):
        dr = ImageDraw.Draw(im)
        if trees:
            firs(dr, line, W, 40 + i, trees[0] * k, trees[1] * k, tone)
        dr.polygon([(0, H)] + [(q, line(q)) for q in range(0, W + 8, 8)] + [(W, H)], fill=tone)
        if i == 2:                                             # a farm, where they have the lamp on already
            for ox, wide, tall in ((0, 26, 13), (30, 16, 10)):
                bx = .27 * W + ox * k
                by = line(bx) + 5 * k
                dr.rectangle([bx, by - tall * k, bx + wide * k, by + 2 * k], fill="#3d3650")
                dr.polygon([(bx - 2 * k, by - tall * k), (bx + wide * k / 2, by - (tall + 11) * k), (bx + (wide + 2) * k, by - tall * k)], fill="#33304a")
            lamp = Image.new("L", im.size, 0)
            ld = ImageDraw.Draw(lamp)
            for ox in (5, 16):
                bx, by = .27 * W + ox * k, line(.27 * W) + 1 * k
                ld.rectangle([bx, by - 8 * k, bx + 5 * k, by - 2 * k], fill=255)
            im.paste(Image.new("RGB", im.size, "#ffcf7a"), (0, 0), lamp.filter(ImageFilter.GaussianBlur(1.2 * k)))
        if i < 3:                                              # mist lies between them
            fog = np.zeros((H, W), np.float32)
            cut = np.array([line(q) for q in range(W)])
            rows = np.arange(H)[:, None]
            fog = np.clip((rows - cut[None, :] - 6 * k) / (.05 * H), 0, 1) * .42
            im.paste(Image.new("RGB", im.size, ("#e39a76", "#b87c7c", "#7a5e76")[i]), (0, 0), Image.fromarray((fog * 255).astype(np.uint8)))
    a = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255
    # Poured glass bends what is behind it, by a finger's breadth of the hills.
    wx, wy = cloud(h, w, 2.4, 1, 7) * 1.7, cloud(h, w, 2.4, 1, 7) * 1.4
    yy, xx = np.mgrid[0:h, 0:w]
    fx, fy = np.clip(xx + wx, 0, w - 1.001), np.clip(yy + wy, 0, h - 1.001)
    ix, iy = fx.astype(int), fy.astype(int)
    tx, ty = (fx - ix)[..., None], (fy - iy)[..., None]
    a = (a[iy, ix] * (1 - tx) + a[iy, ix + 1] * tx) * (1 - ty) + (a[iy + 1, ix] * (1 - tx) + a[iy + 1, ix + 1] * tx) * ty
    for px, py in ((.18, .06), (.44, .035), (.61, .10), (.86, .05), (.30, .14)):
        d = np.hypot(xx - px * w, yy - py * h)
        a += (np.exp(-(d / 2.0) ** 2) * .42)[..., None]
    return a


def beside(w, h):
    """Frosted glass by the door, that somebody's plant is standing against on the other side. What touches the glass is
    sharp, and the rest is not."""
    k = 2
    W, H = w * k, h * k
    x, y = grid(W, H)
    v = 1 - y
    a = np.dstack([np.interp(v, (0, .35, 1), [hexed(c)[i] for c in ("#d79a58", "#f0c078", "#ffe0a8")]) for i in range(3)])
    wide = W / .28                                             # points to a metre
    for blur, tone, dark, leaves in (
            (11, "#8a8a54", .48, ((-.34, 1.32, -.02, .034), (.30, 1.50, .02, .036), (.55, 1.05, .03, .034), (-.60, .95, -.03, .034))),
            (5, "#5d7448", .66, ((.12, 1.24, .015, .036), (-.18, 1.05, -.03, .038), (.42, .82, .02, .036))),
            (3.2, "#3f5f3e", .74, ((-.36, .78, -.01, .040), (.10, .92, .025, .036)))):
        im = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(im)
        for lean, long, foot, half in leaves:
            left, right = [], []
            for j in range(33):
                t = j / 32
                cx = .14 + foot + lean * .34 * t * t + .012 * math.sin(t * 5 + foot * 90)
                cy = .34 + long * t * (1 - .10 * abs(lean) * t)
                b = half * math.sin(math.pi * max(0, (t - .22) / .78) ** .85) if t > .22 else 0
                b = max(b, .0035 * (1 - t))
                left.append(((cx - b) * wide, H - cy / 2.08 * H))
                right.append(((cx + b) * wide, H - cy / 2.08 * H))
            d.polygon(left + right[::-1], fill=255)
        if blur == 5:
            top, low = H - .36 / 2.08 * H, H - .04 / 2.08 * H
            d.polygon([(.045 * wide, top), (.235 * wide, top), (.210 * wide, low), (.070 * wide, low)], fill=255)
            d.rectangle([.036 * wide, top - 4 * k, .244 * wide, top + 14 * k], fill=255)
        m = np.asarray(im.filter(ImageFilter.GaussianBlur(blur * k)), np.float32)[..., None] / 255 * dark
        a = a * (1 - m) + hexed(tone) * m
    grain = cloud(H, W, .8, 30, 700)[..., None]
    a = np.clip(a * (1 + .022 * grain), 0, 1)
    return np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((w, h), Image.LANCZOS), np.float32) / 255


def views():
    """The window on the left of the picture, 824 points wide, and from 836 the 176 of the glass by the door."""
    a = np.zeros((1024, 1024, 3), np.float32)
    left, right = evening(824, 1024), beside(176, 1024)
    a[:, :824], a[:, 836:1012] = left, right
    a[:, 824:830], a[:, 830:836] = left[:, -1:], right[:, :1]
    a[:, 1012:] = right[:, -1:]
    keep("views_x.jpg", a, 92)


def letters():
    """Two that somebody has not fetched yet. Nobody can read who they are for."""
    k = 3
    im = Image.new("RGB", (512 * k, 512 * k), "#efe4cc")
    d = ImageDraw.Draw(im)
    own = np.random.default_rng(8)

    def hand(x, y, long, size=9):
        pts = []
        for i in range(int(long / 2)):
            t = i * 2
            pts.append(((x + t) * k, (y - size * .5 * abs(math.sin(t * .33 + own.uniform(-.2, .2))) - (size * .7 if own.random() < .07 else 0)) * k))
        d.line(pts, fill="#33415c", width=int(1.6 * k), joint="curve")
    # A cream one, with a hare on the stamp.
    d.rectangle([0, 0, 512 * k, 256 * k], fill="#efe4cc")
    d.rectangle([420 * k, 18 * k, 490 * k, 104 * k], fill="#f8f2e2")
    d.rectangle([427 * k, 25 * k, 483 * k, 97 * k], fill="#2b6354")
    d.ellipse([438 * k, 34 * k, 474 * k, 70 * k], fill="#e9c877")
    d.ellipse([442 * k, 60 * k, 468 * k, 80 * k], fill="#f4ead2")
    d.ellipse([436 * k, 50 * k, 450 * k, 64 * k], fill="#f4ead2")
    d.line([446 * k, 52 * k, 458 * k, 34 * k], fill="#f4ead2", width=5 * k)
    for q in (30, 24):
        d.arc([(400 - q) * k, (60 - q) * k, (400 + q) * k, (60 + q) * k], 0, 360, fill="#6b6a70", width=int(1.6 * k))
    for j in range(4):
        d.line([((430 + i) * k, (44 + 9 * j + 3 * math.sin(i * .22)) * k) for i in range(0, 60, 2)], fill="#6b6a70", width=int(1.5 * k))
    hand(180, 130, 170, 13), hand(180, 160, 140, 11), hand(180, 190, 110, 11)
    # And one that came by air.
    d.rectangle([0, 256 * k, 512 * k, 512 * k], fill="#dfe6e4")
    for i in range(-2, 40):
        for y0, y1 in ((258, 272), (496, 510)):
            c = ("#a63d2f", None, "#2b5272", None)[i % 4]
            if c:
                x0 = i * 14
                d.polygon([((x0 + 7) * k, y0 * k), ((x0 + 21) * k, y0 * k), ((x0 + 14) * k, y1 * k), (x0 * k, y1 * k)], fill=c)
    hand(190, 400, 160, 13), hand(190, 430, 130, 11)
    a = np.asarray(im.resize((512, 512), Image.LANCZOS), np.float32) / 255
    keep("letters_x.jpg", a * (1 + .014 * cloud(512, 512, .7, 8, 256)[..., None]), 90)


if __name__ == "__main__":
    every = (veneer, brass, coat, render, plush, knit, ply, coir, felt, glasses, leaf, views, letters)
    for make in every:
        if len(sys.argv) < 2 or make.__name__ in sys.argv[1:]:
            make()
