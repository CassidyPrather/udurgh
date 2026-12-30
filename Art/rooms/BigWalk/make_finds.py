"""What one picks up on the beach, all in one picture: finds_big.jpg and finds_big_n.jpg, 2048 by 1024. None of it is photographed.

    uv run --with numpy --with pillow Art/rooms/BigWalk/make_finds.py

CELLS says what lies where, in pixels from the top left; BigWalk.py has the same list. A valve goes from beak (top) to lip, and round it by the
angle at its beak. A whorl goes from its suture (top) to its foot, and along by the way round, as BigWalk.py's coil() has it. A sea star lies as
seen from above. The white cell is for whatever has its colour from its corners."""
import math
import pathlib

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = pathlib.Path(__file__).resolve().parents[3] / "Assets/Udurgh/Rooms/BigWalk/Textures"
W, H, TAU = 2048, 1024, math.tau
CELLS = dict(whelk=(0, 0, 1024, 224), warrener=(0, 224, 1024, 224), pipi=(0, 448, 512, 288), cockle=(512, 448, 512, 288), scallop=(0, 736, 512, 288),
             plain=(512, 736, 512, 288), star_a=(1024, 0, 340, 340), star_b=(1364, 0, 340, 340), star_c=(1704, 0, 340, 340),
             soda=(1024, 344, 512, 236), squash=(1536, 344, 512, 236), ginger=(1024, 584, 760, 200), neck=(1024, 788, 512, 60), end=(1800, 584, 200, 200),
             crown=(1800, 788, 120, 120), under_8=(1024, 852, 172, 172), under_5=(1200, 852, 172, 172))
PAD = 3
dice = np.random.default_rng(1859)
colour, high = np.ones((H, W, 3)), np.zeros((H, W))
rgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def cloud(h, w, low=1, top=999, power=1.5, stretch=(1, 1)):
    fx, fy = np.meshgrid(np.fft.fftfreq(w, 1 / w) * stretch[0] * h / w, np.fft.fftfreq(h, 1 / h) * stretch[1])
    far = np.maximum(np.hypot(fx, fy), 1)
    out = np.real(np.fft.ifft2(np.fft.fft2(dice.standard_normal((h, w))) * far ** -power * (far >= low) * (far <= top)))
    return (out - out.mean()) / out.std()


def lay(under, over, how):
    """One colour over another, as thick as how says."""
    under, over = (rgb(c) if isinstance(c, str) else c for c in (under, over))
    return under + (over - under) * np.clip(how, 0, 1)[..., None]


def grid(name):
    """How far across and down each pixel is, from 0 to 1 inside the padding, and past that in it."""
    w, h = CELLS[name][2:]
    return np.meshgrid((np.arange(w) + .5 - PAD) / (w - 2 * PAD), (np.arange(h) + .5 - PAD) / (h - 2 * PAD))


def put(name, a, bumps=None):
    x, y, w, h = CELLS[name]
    colour[y:y + h, x:x + w] = a
    if bumps is not None:
        high[y:y + h, x:x + w] = bumps


# -- shells ------------------------------------------------------------------------------------------------------------------
def whelk():
    """Dicathais orbita, the cart-rut shell: cords like the ruts of a cart, and scales where each day's growth crossed them."""
    u, v = grid("whelk")
    h, w = u.shape
    mess, fine = cloud(h, w, 3, 40), cloud(h, w, 20, 200, 1)
    cord = .5 - .5 * np.cos(TAU * 8 * v)
    scale = (u * 190 + 1.3 * mess + 2.2 * v) % 1
    a = lay("#b39a7c", "#efe6d6", smooth(cord + .12 * mess, .10, .62))
    a = lay(a, "#9c7f62", .55 * smooth(cloud(h, w, 1, 12), .4, 1.8) * (1 - cord))
    a = lay(a, "#fffaf0", .5 * smooth(cord + .25 * fine, .85, 1.25))
    a = lay(a, "#a5886a", .30 * smooth(scale, .82, .98) * (1 - .5 * cord))
    a = lay(a, "#d8b98c", .35 * smooth(cloud(h, w, 1, 6, 1.5, (3, 1)), .2, 1.6))
    put("whelk", a * (1 + .025 * fine[..., None]), 2.2 * cord + 1.1 * scale * smooth(cord, .1, .9) + .25 * fine)


def warrener():
    """Lunella undulata: green, with white lightning from its suture to its foot; chalk at the tip, where the sea has had it longest."""
    u, v = grid("warrener")
    h, w = u.shape
    mess, fine, blot = cloud(h, w, 2, 24), cloud(h, w, 20, 200, 1), cloud(h, w, 1, 8)
    turns, grown = 4.0, 2.3
    lo = grown ** -turns
    way = np.log(np.clip(u, 0, 1.01) * (1 - lo) + lo) / math.log(grown)                        # in turns, back from the mouth
    zig = np.abs(((v * 3.6 + .10 * blot) % 1) - .5) * 2
    bolt = np.abs((way * 17 + .85 * zig + .22 * mess) % 1 - .5) * 2
    a = lay("#566b45", "#85965f", .5 + .45 * blot)
    a = lay(a, "#39502f", .5 * smooth((u * 120 + mess) % 1, .7, 1))
    a = lay(a, "#efeedd", .94 * smooth(bolt + .10 * fine, .55, .74))
    a = lay(a, "#8d6f45", .35 * smooth(cloud(h, w, 2, 20), .6, 1.8))
    a = lay(a, "#f3efe2", smooth(v + .02 * mess, .84, .97))
    old = smooth(-way + .22 * blot, 2.0, 2.9)
    a = lay(a, lay("#d9d3c6", "#b9b0a6", smooth(mess, -.5, 1)), .92 * old)
    rib = .5 - .5 * np.cos(TAU * 9 * v)
    put("warrener", a * (1 + .02 * fine[..., None]), .8 * rib * (1 - old) + .5 * ((u * 120 + mess) % 1) + .2 * fine + 1.1 * old * mess)


def grown(name, ribs, rows, warp=.004):
    """The lines of growth of a valve: closer together towards its lip."""
    u, v = grid(name)
    h, w = u.shape
    mess, fine = cloud(h, w, 1, 9, 1.5, (1, 3)), cloud(h, w, 20, 160, 1)
    at = np.clip(np.clip(v, 0, 1.02) + warp * mess, 0, None)
    return u, v, mess, fine, (at ** 1.5 * rows) % 1, at, (.5 - .5 * np.cos(TAU * ribs * u) if ribs else 0 * u)


def pipi():
    u, v, mess, fine, line, at, _ = grown("pipi", 0, 44)
    a = lay("#e9d7bd", "#f6ecdc", .5 + .4 * mess)
    for mid, wide, tone, k in ((.28, .05, "#b58792", .8), (.46, .035, "#c79aa0", .7), (.63, .055, "#a77c8c", .75), (.80, .03, "#c9a0a2", .6), (.90, .02, "#b89a78", .6)):
        a = lay(a, tone, k * np.exp(-((at - mid) / wide) ** 2))
    a = lay(a, "#fff8ec", .30 * smooth(np.cos(TAU * 7 * u + 1.2 * mess) + .3 * fine, .3, 1.2) * smooth(v, .1, .4))                   # rays, hardly there
    a = lay(a, "#8f7458", .42 * smooth(line + .02 * fine, .66, .95))
    a = lay(a, "#cdb88c", .55 * smooth(at, .93, 1.0))
    a = lay(a, "#fffdf6", .7 * smooth(.16 - v + .03 * mess, 0, .10))                                                                 # rubbed white at the beak
    put("pipi", a, 1.0 * line + .12 * fine)


def cockle():
    """Anadara trapezia, the Sydney cockle: 28 broad ribs, and a brown velvet coat that the beach has half worn off."""
    u, v, mess, fine, line, at, rib = grown("cockle", 28, 30)
    a = lay("#8d7459", "#efe7d8", smooth(rib + .10 * fine, .18, .66))
    a = lay(a, "#b9a183", .45 * smooth(line, .72, 1) * rib)
    coat = smooth(at + .16 * mess + .06 * fine, .74, .95)
    a = lay(a, lay("#4d3826", "#7c5f42", rib), .82 * coat)
    a = lay(a, "#fbf6ec", .6 * smooth(.30 - v + .05 * mess, 0, .18) * (.4 + .6 * rib))
    put("cockle", a, 3.0 * rib + 1.0 * line * rib + .3 * fine)


def scallop():
    """Mimachlamys asperrima, the doughboy: 23 ribs with scales on them, banded in plum and rose."""
    u, v, mess, fine, line, at, rib = grown("scallop", 23, 26)
    a = lay("#c3a0b8", "#eed8dc", .5 + .45 * mess)
    for mid, wide, tone, k in ((.22, .07, "#f3e3dd", .7), (.42, .06, "#8f6480", .75), (.60, .04, "#f0d9dc", .6), (.74, .06, "#9a6a86", .75), (.93, .05, "#7e5270", .7)):
        a = lay(a, tone, k * np.exp(-((at - mid) / wide) ** 2) * (.75 + .25 * rib))
    a = lay(a, "#f7ece6", .8 * smooth(np.sin(TAU * 5 * u + 2 * mess + 9 * at) + .5 * cloud(*u.shape, 4, 30), .9, 1.5))                 # and flecked
    a = lay(a, "#6c4066", .45 * (1 - smooth(rib, .05, .5)))
    a = lay(a, "#fff4ee", .50 * smooth(line, .70, .95) * smooth(rib, .55, .95))
    put("scallop", a, 2.6 * rib + 1.8 * line * smooth(rib, .4, .95) + .2 * fine)


# -- sea stars ---------------------------------------------------------------------------------------------------------------
def plates(n, across, warp=.10):
    """A skin of little plates: how far to the middle of the nearest one, how far to its edge, and a number for each."""
    y, x = np.mgrid[0:n, 0:n] / n * across
    x, y = x + warp * cloud(n, n, 3, 30), y + warp * cloud(n, n, 3, 30)
    px, py, kind = dice.random((3, across + 2, across + 2))
    ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
    best, second, who = np.full((n, n), 9.0), np.full((n, n), 9.0), np.zeros((n, n))
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            cx, cy = np.clip(ix + a, 0, across + 1), np.clip(iy + b, 0, across + 1)
            d = np.hypot(cx + .2 + .6 * px[cy, cx] - x, cy + .2 + .6 * py[cy, cx] - y)
            near = d < best
            second = np.where(near, best, np.minimum(second, d))
            who, best = np.where(near, kind[cy, cx], who), np.where(near, d, best)
    return best, second - best, who


def about(name, arms):
    """Each pixel by how far it is from the middle, and how far round from the middle of the arm it is in, in turns of one arm."""
    u, v = grid(name)
    x, y = u * 2.08 - 1.04, 1.04 - v * 2.08                     # x to the right, z up the picture
    q = np.arctan2(x, y) / TAU * arms
    return np.hypot(x, y), np.abs(q - np.round(q)) * 2, np.round(q).astype(int) % arms


def carpet(name, tones, spots, seed):
    """Meridiastra calcar. No two are alike: every plate has made up its own mind, but its neighbours have been listened to."""
    far, off, arm = about(name, 8)
    n = far.shape[0]
    mid, edge, who = plates(n, 62)
    mess, big = cloud(n, n, 3, 14), cloud(n, n, 2, 7)
    pick = big + .55 * mess + .75 * (who - .5) * 2
    a = lay(tones[0], tones[1], smooth(pick, -.5, .3))
    a = lay(a, tones[2], smooth(pick, .65, 1.0))
    ridge = smooth(1 - off - .25 + .10 * mess, .30, .62) * smooth(far, .16, .4) * (1 - smooth(far, .80, 1.0))
    a = lay(a, spots, .80 * ridge * (who > .36))
    a = lay(a, tones[2], .8 * np.exp(-((far - .15 - .02 * mess) / .05) ** 2) * (who > .3))
    a = lay(a, "#e8d7b0", .55 * smooth(far - (.62 + .38 * (1 - off)), -.10, .02) * (who > .45))
    a = lay(a, a * .62, 1 - smooth(edge, .02, .20))
    a = lay(a, a * 1.20, smooth(.30 - mid, 0, .25) * .8)
    put(name, a, 2.6 * smooth(edge, .0, .35) + .8 * smooth(.45 - mid, 0, .4))


def granular():
    """Uniophora granifera: brick and orange, with blunt pale knobs in a zigzag up each arm, and smaller ones everywhere."""
    far, off, arm = about("star_c", 5)
    n = far.shape[0]
    mid, edge, who = plates(n, 44)
    mess = cloud(n, n, 2, 14)
    side = far * np.sin(off * math.pi / 5)
    a = lay("#8f3f24", "#c4642f", smooth(mess + .6 * (who - .5), -.9, .8))
    a = lay(a, "#7a3427", .5 * smooth(side, .10, .18))
    a = lay(a, a * .62, 1 - smooth(edge, .02, .30))
    knob = smooth(.34 - mid, 0, .10) * (who > .34)
    a = lay(a, "#f0c58c", .88 * knob)
    put("star_c", a, 1.6 * smooth(edge, 0, .3) + 4.0 * np.sqrt(np.clip(1 - (mid / .36) ** 2, 0, 1)) * (who > .34))


def under(name, arms, base, foot):
    """Pale underneath: a groove along each arm, two rows of feet in it, and where the grooves meet, a mouth."""
    far, off, arm = about(name, arms)
    n = far.shape[0]
    mid, edge, who = plates(n, 40)
    side = far * np.sin(off * math.pi / arms)
    wide = .050 * (1 - .55 * far)
    a = lay(base, "#f5e2b8", .5 * who)
    a = lay(a, a * .74, 1 - smooth(edge, .02, .30))
    groove = (1 - smooth(side, wide * .8, wide * 1.5)) * (1 - smooth(far, .90, .97))
    a = lay(a, "#8d5b3a", .85 * groove)
    feet = groove * smooth(np.sin(far * 150), -.1, .5) * smooth(side, wide * .15, wide * .4) * (1 - smooth(side, wide * .85, wide * 1.1))
    a = lay(a, foot, .95 * feet)
    a = lay(a, "#3a2018", 1 - smooth(far, .035, .065))
    put(name, a, 1.2 * smooth(edge, 0, .3) * (1 - groove) - 3 * groove + 2 * feet)


# -- what was in the esky ----------------------------------------------------------------------------------------------------
def font(size, weight="Bold SemiCondensed"):
    f_ = ImageFont.truetype("bahnschrift.ttf", size)
    f_.set_variation_by_name(weight)
    return f_


def script(size):
    return ImageFont.truetype("georgiaz.ttf", size)


def canvas(name, ground, k=4):
    w, h = CELLS[name][2:]
    im = Image.new("RGB", (w * k, h * k), ground)
    return im, ImageDraw.Draw(im), w * k, h * k


def printed(name, im, fade=.02):
    w, h = CELLS[name][2:]
    a = np.asarray(im.resize((w, h), Image.LANCZOS), np.float64) / 255
    put(name, a * (1 + fade * np.clip(cloud(h, w, 1, 30), -2, 2))[..., None])


def wave(d, w, y, amp, turns, thick, fill, start=0.0):
    pts = [(x, y + amp * math.sin(TAU * (turns * x / w + start)) + .35 * amp * math.sin(TAU * (2 * turns * x / w + start * 1.7))) for x in range(0, w + 8, 8)]
    d.polygon([(x, y - thick / 2) for x, y in pts] + [(x, y + thick / 2) for x, y in pts[::-1]], fill=fill)


def small_print(d, x, y, w, fill, rows=5):
    """What nobody reads, and the bars that a till does."""
    for k in range(rows):
        at = x
        while at < x + w * (1 if k < rows - 1 else .6):
            long = int(dice.integers(14, 46))
            d.rectangle((at, y + k * 22, min(at + long, x + w), y + k * 22 + 8), fill=fill)
            at += long + 12


def bars(d, x, y, w, h):
    d.rectangle((x - 14, y - 12, x + w + 14, y + h + 12), fill="#fbf7ec")
    at = x
    while at < x + w:
        t = int(dice.choice((4, 4, 8, 12)))
        d.rectangle((at, y, min(at + t, x + w), y + h), fill="#20262c")
        at += t + int(dice.choice((5, 9, 13)))


def soda():
    im, d, w, h = canvas("soda", "#c23a2b")
    cream, dark = "#f7ecd2", "#7d1d18"
    for x0 in (0, w // 2):
        d.pieslice((x0 + 60, h * .10, x0 + w // 2 - 140, h * 1.62), 180, 360, fill="#d9573c")
    d.rectangle((0, h * .33, w, h * .70), fill=cream)
    wave(d, w, h * .33, 26, 2, 78, cream)
    wave(d, w, h * .70, 26, 2, 78, cream, .1)
    wave(d, w, h * .262, 26, 2, 14, "#f0b04a")
    wave(d, w, h * .768, 26, 2, 14, "#f0b04a", .1)
    for k in range(2):
        x = w * (.22 + .5 * k)
        d.text((x, h * .435), "Creaming", font=script(156), fill=dark, anchor="mm")
        d.text((x + 6, h * .625), "SODA", font=font(170, "Bold"), fill="#c23a2b", anchor="mm")
        for j in range(26):                                       # what comes up through it
            q, s = j * 2.39996, 10 + (j * 7) % 22
            bx, by = x + math.cos(q) * (90 + 11 * j), h * (.90 - .0 * j) + math.sin(q) * 46
            d.ellipse((bx - s, by - s, bx + s, by + s), outline=cream, width=6)
        d.text((x, h * .125), "chilled is best", font=script(74), fill=cream, anchor="mm")
    small_print(d, int(w * .435), int(h * .44), 160, "#9a4a3c")
    bars(d, int(w * .935), int(h * .43), 100, 170)
    printed("soda", im)


def squash():
    im, d, w, h = canvas("squash", "#2b857d")
    pale, sun = "#f6f1d8", "#f3cf45"
    for k in range(-12, 26):                                      # the stripes of a deck chair
        d.polygon([(k * 96, h), (k * 96 + 44, h), (k * 96 + 44 + 210, 0), (k * 96 + 210, 0)], fill="#328f86")
    d.rectangle((0, h * .015, w, h * .055), fill=sun)
    d.rectangle((0, h * .945, w, h * .985), fill=sun)
    for k in range(2):
        x, y, q = w * (.22 + .5 * k), h * .40, h * .315
        d.ellipse((x - q, y - q, x + q, y + q), fill="#e0b52f")
        d.ellipse((x - q * .93, y - q * .93, x + q * .93, y + q * .93), fill=pale)
        for j in range(10):
            a0, a1 = 36 * j + 3.4, 36 * j + 32.6
            c = q * .84
            m = math.radians((a0 + a1) / 2)
            ox, oy = x + math.cos(m) * q * .09, y + math.sin(m) * q * .09
            d.pieslice((ox - c * .92, oy - c * .92, ox + c * .92, oy + c * .92), a0, a1, fill="#f5d75a")
        d.rounded_rectangle((x - 400, h * .60, x + 400, h * .86), 60, fill=pale, outline="#1d5a56", width=10)
        d.text((x, h * .672), "LEMON", font=font(140, "Bold"), fill="#1d5a56", anchor="mm")
        d.text((x, h * .79), "Squash", font=script(128), fill="#c98a1e", anchor="mm")
    small_print(d, int(w * .44), int(h * .30), 150, pale, 6)
    bars(d, int(w * .935), int(h * .30), 100, 190)
    printed("squash", im)


def ginger():
    im, d, w, h = canvas("ginger", "#f0dfb0", 3)
    green, ink = "#2c6246", "#5a3214"
    d.rectangle((0, 0, w, h * .10), fill=green)
    d.rectangle((0, h * .90, w, h), fill=green)
    d.rectangle((0, h * .125, w, h * .145), fill="#b8842f")
    d.rectangle((0, h * .855, w, h * .875), fill="#b8842f")
    hill = lambda f_, a, s: [(0, h * .855)] + [(x, h * (f_ - a * math.sin(TAU * (2 * x / w + s)) - a * .4 * math.sin(TAU * (6 * x / w + s * 3)))) for x in range(0, w + 1, 12)] + [(w, h * .855)]
    for k in range(2):
        x = w * (.25 + .5 * k)
        d.pieslice((x - 250, h * .30, x + 250, h * .30 + 500), 180, 360, fill="#f3c25a")
        for j in range(13):
            a = math.pi * (1 + (j + .5) / 13)
            d.line((x + math.cos(a) * 275, h * .30 + 250 + math.sin(a) * 275, x + math.cos(a) * 330, h * .30 + 250 + math.sin(a) * 330), fill="#d99a35", width=12)
    d.polygon(hill(.68, .05, .1), fill="#d39a4a")
    d.polygon(hill(.77, .035, .45), fill="#a9672c")
    for k in range(2):
        x = w * (.25 + .5 * k)
        d.text((x, h * .44), "Ginger Beer", font=script(134), fill="#f0dfb0", anchor="mm", stroke_width=16, stroke_fill="#f0dfb0")
        d.text((x, h * .44), "Ginger Beer", font=script(134), fill=ink, anchor="mm")
        d.text((x, h * .80), "BREWED  WITH  THE  ROOT", font=font(44), fill="#f0dfb0", anchor="mm")
    small_print(d, int(w * .465), int(h * .32), 150, "#8a6a3c", 5)
    printed("ginger", im, .03)
    im, d, w, h = canvas("neck", "#f0dfb0")
    d.rectangle((0, 0, w, h * .16), fill=green)
    d.rectangle((0, h * .84, w, h), fill=green)
    for k in range(18):
        x = w * (k + .5) / 18
        d.polygon([(x, h * .27), (x + 34, h * .5), (x, h * .73), (x - 34, h * .5)], fill="#b8842f" if k % 2 else green)
    printed("neck", im, .03)


def metal():
    """The end of a can: what one tears, pressed into it in lines. And the top of a crown."""
    u, v = grid("end")
    n = u.shape[0]
    x, y = u * 2 - 1, 1 - v * 2
    far = np.hypot(x, y)
    spun = cloud(n, n, 6, 60, 1)
    a = np.full((n, n, 3), .80) * (1 + .012 * spun[..., None])
    mouth = np.hypot(x / .36, (y + .44) / .33)
    score = np.exp(-((mouth - 1) / .045) ** 2)
    panel = np.hypot(x / .50, (y + .10) / .80)
    a = lay(a, "#8d9196", .75 * score + .35 * np.exp(-((panel - 1) / .03) ** 2) + .4 * np.exp(-((far - .93) / .03) ** 2))
    a = lay(a, "#f2f4f6", .6 * np.exp(-((far - .87) / .03) ** 2))
    put("end", a, -3 * score - 2.2 * smooth(1 - panel, -.02, .04) + 2.5 * smooth(1 - mouth, .1, .3))
    im, d, w, h = canvas("crown", "#d9b04a")
    d.ellipse((w * .10, h * .10, w * .90, h * .90), fill="#2c6246")
    d.ellipse((w * .14, h * .14, w * .86, h * .86), outline="#f0dfb0", width=10)
    for j in range(13):                                           # half a sun, as on the label
        q = math.pi * (1 + (j + .5) / 13)
        d.line((w * .5 + math.cos(q) * w * .20, h * .60 + math.sin(q) * w * .20, w * .5 + math.cos(q) * w * .30, h * .60 + math.sin(q) * w * .30), fill="#f3c25a", width=12)
    d.pieslice((w * .34, h * .44, w * .66, h * .76), 180, 360, fill="#f3c25a")
    d.rectangle((w * .24, h * .63, w * .76, h * .655), fill="#f0dfb0")
    printed("crown", im)


whelk(), warrener(), pipi(), cockle(), scallop()
carpet("star_a", ("#2f5560", "#5f8c8a", "#c9793f"), "#d08a4c", 1)
carpet("star_b", ("#8f4a28", "#cf8a52", "#3f7f78"), "#2f6b6a", 2)
granular()
under("under_8", 8, "#e2b878", "#fff0cf")
under("under_5", 5, "#e8c088", "#fff4dc")
soda(), squash(), ginger(), metal()
dx, dy = (np.roll(high, 1, 1) - np.roll(high, -1, 1)) * .22, (np.roll(high, 1, 0) - np.roll(high, -1, 0)) * .22
bump = np.dstack([dx, -dy, np.ones_like(dx)])
save = lambda name, a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(OUT / name, quality=92, subsampling=0)
save("finds_big.jpg", colour)
save("finds_big_n.jpg", bump / np.linalg.norm(bump, axis=2, keepdims=True) * .5 + .5)
print("[finds] done")
