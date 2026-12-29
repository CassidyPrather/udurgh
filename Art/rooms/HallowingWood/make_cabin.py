"""Paints the shack's boards, its door and its corner posts, each with the weather it has had: hw_cabin_big_x.jpg and its relief.

    uv run --with pillow --with numpy Art/rooms/HallowingWood/make_cabin.py

The wood is the shared picture of planks. Where every board and nail is comes from boards.py, which camp.py builds from.
"""
import pathlib
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import boards as b  # noqa: E402

ASSETS = pathlib.Path(__file__).resolve().parents[3] / "Assets/Udurgh"
OUT = ASSETS / "Rooms/HallowingWood/Textures"
rng = np.random.default_rng(1911)
STRIPS = [(.028, .145), (.170, .295), (.320, .437), (.462, .578), (.604, .720), (.746, .860), (.885, .995)]
WOOD = Image.open(ASSETS / "Shared/Textures/planks_c.jpg").convert("RGB")


def field(h, w, across, down):
    """Noise whose spots are so many dots wide and high. Its spread is 1."""
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None]
    out = np.fft.ifft2(np.fft.fft2(rng.normal(size=(h, w))) * np.exp(-2 * ((fx * across) ** 2 + (fy * down) ** 2) * 4)).real
    return (out - out.mean()) / out.std()


def ramp(x, a, b_):
    x = np.clip((x - a) / (b_ - a), 0, 1)
    return x * x * (3 - 2 * x)


def lay(img, colour, k):
    """Lets a colour in, by k from 0 to 1."""
    k = np.clip(k, 0, 1)[..., None]
    img[:] = img * (1 - k) + np.array(colour, float) * k


def plank(long, wide, px):
    """The wood of one board, its grain along its length: long by wide dots, at px dots to the metre."""
    s0, s1 = STRIPS[rng.integers(7)]
    n = round(1.2 * px)
    im = WOOD.crop((round(s0 * 1024), 0, round(s1 * 1024), 1024)).resize((wide, n), Image.LANCZOS)
    im = np.asarray(im, float)
    if rng.random() < .5:
        im = im[:, ::-1]
    at = (np.arange(long) + rng.integers(2 * n)) % (2 * n)  # there and back again, so that no end shows
    return im[np.where(at < n, at, 2 * n - 1 - at)].transpose(1, 0, 2)


def weathered(long, wide, px, tone, tint):
    """Grey wood: its grain has opened, and the soft of it has washed out."""
    im = plank(long, wide, px)
    im = (im - im.mean((0, 1))) * 1.35 + im.mean((0, 1))
    grain, open_ = field(wide, long, 70, 1.1), field(wide, long, 46, .7)
    im *= (1 + .10 * grain + .11 * field(wide, long, 60, 9))[..., None]
    crack = ramp(open_, 2.0, 2.7)
    im *= 1 - .55 * crack[..., None]
    return im * tone * np.array(tint), grain * .25 - crack * 2.2


def wall(name, gaps):
    left, top, w, h = b.PLACE[name]
    px, img, high = b.PX, np.zeros((h, w, 3)), np.zeros((h, w))
    up = lambda y: h - 1 - (y - b.LOW + b.LAP) * px  # which line of dots a height is
    all_ = b.boards(name)
    deck = rng.permutation(len(all_)) / len(all_)
    for (j, s0, s1, _, _), kind in zip(all_, deck):
        # Most are grey. Some have had the rain more than others; now and then one is newer than the rest.
        if kind < .30:
            tone, tint = rng.uniform(.30, .40), (1.0, .93, .84)
        elif kind > .90 and s1 - s0 < 2.5:
            tone, tint = rng.uniform(.80, .90), (1.03, .95, .84)
        else:
            warm = rng.uniform(0, 1)
            tone, tint = .42 + .52 * (kind - .30), (1.0, .985 - .025 * warm, .97 - .09 * warm)
        y0, y1 = b.LOW + j * b.ROW - b.LAP, b.LOW + (j + 1) * b.ROW
        a, c, t, f = round(s0 * px), min(w, round(s1 * px)), max(0, round(up(y1))), min(h, round(up(y0)) + 1)
        wood, relief = weathered(c - a, f - t, px, tone, tint)
        line = np.arange(f - t)[:, None] / px  # metres from its top
        # The next one hangs over the top of it: what is under there never dries, and hardly sees the light.
        shade = 1 - .74 * np.exp(-np.maximum(0, line - b.LAP) / .011) - .26 * np.exp(-np.maximum(0, line - b.LAP) / .045)
        foot = (f - t) / px - line
        shade = np.where(foot < .005, shade * 1.16, shade)  # the edge that is rubbed pale
        wood *= shade[..., None]
        wood[:, :2] *= .35
        wood[:, -2:] *= .35
        img[t:f, a:c], high[t:f, a:c] = wood, relief
    ys, xs = np.mgrid[0:h, 0:w]
    metres, s = (h - 1 - ys) / px + b.LOW - b.LAP, xs / px
    # Rain draws brown and black down over all of it.
    runs = field(h, w, 4, 46) + .5 * field(h, w, 9, 150)
    img *= (1 - .09 * ramp(runs, .6, 2.4) - .26 * ramp(field(h, w, 130, 90), .2, 1.6))[..., None]
    lay(img, (66, 50, 36), .36 * ramp(field(h, w, 60, 50) + .3 * runs, .9, 2.4))
    # Nails, two to a stud on every board, rusting down the wall.
    for j, s0, s1, _, _ in b.boards(name):
        for n in range(int(round(s1 / b.STUD)) + 1):
            at = min(max(n * b.STUD, s0 + .035), s1 - .035)
            if not s0 - .1 < n * b.STUD < s1 + .1:
                continue
            x, y = at * px + rng.uniform(-3, 3), up(b.LOW + j * b.ROW + .022 + rng.uniform(-.004, .004))
            long, wide, dark = rng.uniform(.03, .10) if rng.random() < .72 else rng.uniform(.10, .26), rng.uniform(.7, 1.9), rng.uniform(.35, .85)
            y2 = int(min(h, y + long * px * 1.6))
            sub = np.s_[int(y):y2, max(0, int(x) - 9):int(x) + 10]
            yy, xx = ys[sub] - y, xs[sub] - x - 1.2 * np.sin(ys[sub] / 23 + x)
            lay(img[sub], (40, 27, 19), dark * np.exp(-(xx / wide) ** 2) * np.clip(1 - yy / (long * px * 1.6), 0, 1) ** .8)
            sub = np.s_[max(0, int(y) - 5):int(y) + 6, max(0, int(x) - 5):int(x) + 6]
            r = np.hypot(ys[sub] - y, xs[sub] - x)
            lay(img[sub], (30, 23, 19), np.clip(2.2 - r, 0, 1))
            high[sub] += np.clip(2.4 - r, 0, 1) * 1.5
    # What runs off a sill, a bracket or the end of a head, all of it in one place.
    for x0, x1, y, long, dark in gaps:
        k = np.clip((y - metres) / (long * (1 + .35 * np.clip(field(h, w, 4, 900), -1, 1))), 0, 1)
        side = np.exp(-(np.maximum(0, np.maximum(x0 - s, s - x1)) / .018) ** 2)
        ends = .55 + .60 * (np.exp(-((s - x0) / .07) ** 2) + np.exp(-((s - x1) / .07) ** 2))
        lay(img, (36, 30, 24), dark * side * np.minimum(1, ends) * ramp(y - metres, 0, .06) * (1 - k) ** 1.2 * ramp(field(h, w, 2.6, 60) + .6 * field(h, w, 7, 110), -1.3, 1.6))
    # Damp comes up out of the ground, green where it stays and brown where the rain throws the earth up.
    climb = .40 + .085 * field(h, w, 70, 60) + .045 * field(h, w, 9, 60) + .03 * field(h, w, 3, 7)
    wet = np.clip(1 - (metres - .10) / climb, 0, 1)
    img *= (1 - .45 * wet ** .8)[..., None]
    lay(img, (66, 80, 54), .92 * ramp(wet, .05, .75) * (.72 + .28 * np.clip(field(h, w, 12, 12), -1, 1)))
    splash = field(h, w, 1.6, 1.6) * .045 + field(h, w, 5, 6) * .035 + field(h, w, 60, 20) * .05
    lay(img, (45, 35, 25), .74 * ramp(splash + .25 - metres, -.02, .17))
    lay(img, (46, 42, 32), .55 * ramp(metres + .02 * field(h, w, 30, 20), 2.52, 2.76))  # and soot and web under the eaves
    return img, high


def door():
    left, top, w, h = b.PLACE["door"]
    wide, tall = b.LEAF[1] - b.LEAF[0], b.LEAF[3] - b.LEAF[2]
    px, img, high = w / wide, np.zeros((h, w, 3)), np.zeros((h, w))
    ys, xs = np.mgrid[0:h, 0:w]
    s, y = xs / w * wide, (h - 1 - ys) / h * tall + b.LEAF[2]
    edge, each = np.zeros((h, w)), np.zeros((h, w))
    for i in range(b.PLANKS):
        a, c = round(i * w / b.PLANKS), round((i + 1) * w / b.PLANKS)
        wood, relief = weathered(h, c - a, px, rng.uniform(.72, .98), (.97, .98, .95))
        img[:, a:c], high[:, a:c] = wood.transpose(1, 0, 2), relief.T
        edge[:, a:c] = np.minimum(xs[:, a:c] - a, c - 1 - xs[:, a:c]) / px
        each[:, a:c] = rng.uniform(-.35, .35)
    ring = np.hypot((s - (wide - .085)) / .8, (y - 1.10) / 1.25)
    # How much of the paint is left: least at the edges, round the ring, at the foot, and in long streaks down the grain.
    left_ = (.70 + each + .52 * field(h, w, 2.4, 75) + .34 * field(h, w, 1.3, 22) + .42 * field(h, w, 34, 190)
             - 1.25 * np.exp(-edge / .010) - 2.6 * np.exp(-(ring / .19) ** 2) - 2.4 * np.exp(-np.maximum(0, y - b.LEAF[2]) / .17)
             - 1.0 * np.exp(-np.minimum(s, wide - s) / .035) - .7 * np.exp(-(b.LEAF[3] - y) / .03))
    paint = ramp(left_, -.10, .14)
    thin = ramp(left_, -.75, .1) * (1 - paint)  # where only a stain of it is left in the grain
    red = np.array((92, 45, 37.)) * (1 + .10 * field(h, w, 2, 60) + .13 * field(h, w, 40, 90) + .12 * each)[..., None]
    red = red * (1 - .28 * ramp(field(h, w, 4, 140), .5, 2.0))[..., None] + 26 * ramp(field(h, w, 9, 30), .9, 2.3)[..., None]
    lay(img, (112, 62, 50), .50 * thin)
    img[:] = img * (1 - paint[..., None]) + red * paint[..., None]
    rim = ramp(left_, -.16, -.02) * (1 - paint)
    img *= (1 - .38 * rim)[..., None]
    high += paint * 1.6
    img *= (1 - .85 * np.exp(-edge / .0022))[..., None]
    lay(img, (46, 36, 28), .52 * np.exp(-(ring / .11) ** 2) * (.7 + .3 * np.clip(field(h, w, 10, 10), -1, 1)))  # hands
    for y0 in (.52, 1.86):  # rust from the straps' bolts
        for x0 in (.06, .20, .34, .48):
            x0 -= .01
            lay(img, (52, 30, 19), .75 * np.exp(-((s - x0 - .002 * np.sin(y * 40)) / .0055) ** 2) * (y < y0) * np.clip(1 - (y0 - y) / rng.uniform(.12, .42), 0, 1))
    lay(img, (52, 38, 28), .40 * ramp(field(h, w, 3, 170), .7, 2.0))
    wet = np.clip(1 - (y - b.LEAF[2]) / (.40 + .07 * field(h, w, 30, 60) + .04 * field(h, w, 5, 40)), 0, 1)
    img *= (1 - .40 * wet)[..., None]
    lay(img, (60, 71, 50), .74 * ramp(wet, .1, .85))
    lay(img, (44, 35, 26), .75 * ramp(field(h, w, 2, 3) * .025 + b.LEAF[2] + .07 - y, 0, .08))
    return img, high


def post(w, h):
    px = h / b.POST_HIGH
    wood, relief = weathered(h, w, px, rng.uniform(.40, .62), (1.0, .90, .78))
    img, high = wood.transpose(1, 0, 2).copy(), relief.T
    y = ((h - 1 - np.arange(h)) / px)[:, None] + np.zeros((1, w))
    img *= (1 - .25 * ramp(field(h, w, 4, 200), .3, 1.8))[..., None]
    wet = np.clip(1 - (y - .06) / (.42 + .10 * field(h, w, 12, 60)), 0, 1)
    img *= (1 - .40 * wet)[..., None]
    lay(img, (58, 66, 42), .78 * ramp(wet, .05, .8))
    lay(img, (44, 34, 25), .8 * ramp(.24 + .05 * field(h, w, 2, 3) - y, 0, .14))
    return img, high


sheet, height = np.full((b.SIZE, b.SIZE, 3), 78.), np.zeros((b.SIZE, b.SIZE))


def paste(made, left, top):
    img, high = made
    sheet[top:top + img.shape[0], left:left + img.shape[1]] = img
    height[top:top + img.shape[0], left:left + img.shape[1]] = high


w0, w1, y0, _ = b.WINDOW
paste(wall("side", [(w0 - .09, w1 + .09, y0 - .14, .95, .95), (w0 - .08, w0 + .02, y0 + .1, .9, .5), (w1 - .02, w1 + .08, y0 + .1, .9, .5)]), *b.PLACE["side"][:2])
paste(wall("front", [(.35, .45, 1.80, 1.2, .55), (1.86, 1.96, 1.80, 1.2, .55), (.52, .60, 2.2, 1.3, .5), (1.72, 1.80, 2.2, 1.3, .5)]), *b.PLACE["front"][:2])
paste(door(), *b.PLACE["door"][:2])
for n in range(b.POSTS):
    paste(post(b.POST_AT[2], b.POST_AT[3]), b.POST_AT[0] + n * b.POST_AT[2], b.POST_AT[1])
Image.fromarray(np.clip(sheet, 0, 255).astype("uint8")).save(OUT / "hw_cabin_big_x.jpg", quality=90)
lum = sheet.mean(-1) / 26  # what is dark is deep, more or less
high = lum * .5 + height * .55
dx, dy = (np.roll(high, 1, 1) - np.roll(high, -1, 1)) * .30, (np.roll(high, -1, 0) - np.roll(high, 1, 0)) * .30
long = np.sqrt(dx ** 2 + dy ** 2 + 1)
Image.fromarray((np.stack([dx / long, dy / long, 1 / long], -1) * 127.5 + 127.5).astype("uint8")).save(OUT / "hw_cabin_big_x_n.jpg", quality=90)
