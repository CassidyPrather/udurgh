"""The three paperbacks at the back of the space under Ceri's bed: Textures/books_x.jpg. All of it is drawn here, and none of these
books exist.

    python Art/rooms/CerisMoon/make_books.py
"""
import math
import pathlib
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = pathlib.Path(__file__).resolve().parents[3] / "Assets/Udurgh/Rooms/CerisMoon/Textures/books_x.jpg"
W, H, S = 340, 532, 3
FONTS = pathlib.Path("C:/Windows/Fonts")


def font(name, size):
    try:
        return ImageFont.truetype(str(FONTS / name), int(size * S))
    except OSError:
        return ImageFont.load_default(int(size * S))


class Page:
    """A cover, W by H, drawn S times as large."""

    def __init__(self, top, low):
        self.im = Image.new("RGB", (W * S, H * S), top)
        fade = Image.linear_gradient("L").resize((W * S, H * S))
        self.im.paste(Image.new("RGB", self.im.size, low), (0, 0), fade)
        self.d = ImageDraw.Draw(self.im)

    def smooth(self, pts, steps=8):
        """A closed curve through all of them."""
        n, out = len(pts), []
        for i in range(n):
            p0, p1, p2, p3 = (pts[(i + k - 1) % n] for k in range(4))
            for s in range(steps):
                t = s / steps
                out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3) * S for a, b, c, e in zip(p0, p1, p2, p3)))
        return out

    def blob(self, pts, fill, line=None, wide=2):
        q = self.smooth(pts)
        self.d.polygon(q, fill)
        if line:
            self.d.line([*q, q[0]], line, int(wide * S), joint="curve")

    def poly(self, pts, fill, line=None, wide=2):
        q = [(x * S, y * S) for x, y in pts]
        self.d.polygon(q, fill)
        if line:
            self.d.line([*q, q[0]], line, int(wide * S), joint="curve")

    def stroke(self, pts, fill, wide=2):
        self.d.line([(x * S, y * S) for x, y in pts], fill, int(wide * S), joint="curve")

    def dot(self, x, y, rx, ry, fill, line=None, wide=1.5):
        self.d.ellipse([(x - rx) * S, (y - ry) * S, (x + rx) * S, (y + ry) * S], fill, line, int(wide * S) if line else 0)

    def soft(self, x, y, r, colour, strength=150):
        spot = Image.new("L", self.im.size, 0)
        ImageDraw.Draw(spot).ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=strength)
        self.im.paste(Image.new("RGB", self.im.size, colour), (0, 0), spot.filter(ImageFilter.GaussianBlur(r * S * .45)))
        self.d = ImageDraw.Draw(self.im)

    def words(self, x, y, text, face, size, fill, edge=None, wide=0, turn=0, anchor="mm", spread=0):
        f = font(face, size)
        if turn or spread:
            layer = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
            d, at = ImageDraw.Draw(layer), x * S
            if spread:
                total = sum(d.textlength(c, f) + spread * S for c in text) - spread * S
                at -= total / 2
                for c in text:
                    d.text((at, y * S), c, fill, f, "lm", stroke_width=int(wide * S), stroke_fill=edge)
                    at += d.textlength(c, f) + spread * S
            else:
                d.text((at, y * S), text, fill, f, anchor, stroke_width=int(wide * S), stroke_fill=edge)
            layer = layer.rotate(turn, Image.BICUBIC, center=(x * S, y * S))
            self.im.paste(layer, (0, 0), layer)
            self.d = ImageDraw.Draw(self.im)
        else:
            self.d.text((x * S, y * S), text, fill, f, anchor, stroke_width=int(wide * S), stroke_fill=edge, align="center")

    def star(self, x, y, r, fill, points=4, thin=.28, turn=0):
        self.poly([(x + math.sin(turn + k * math.pi / points) * r * (1 if k % 2 == 0 else thin), y - math.cos(turn + k * math.pi / points) * r * (1 if k % 2 == 0 else thin)) for k in range(points * 2)], fill)

    def done(self):
        return self.im.resize((W, H), Image.LANCZOS)


INK = "#3b2a3c"


def person(p, x, y, k, skin, hair, eyes, locks, coat, shirt, tie, tilt=0, blush=0, wink=False, shades=False, mouth="smile", wide=1.0):
    """Head and shoulders. x, y: the middle of the face; k: half as wide as the face. locks: the hair in front, from his right to his left."""
    c, s = math.cos(tilt), math.sin(tilt)
    P = lambda a, b: (x + (a * c - b * s) * k, y + (a * s + b * c) * k)
    Q = lambda a, b: (x + a * k, y + b * k)
    shade = tuple(int(v * .86) for v in Image.new("RGB", (1, 1), skin).getpixel((0, 0)))
    # behind
    p.blob([P(-1.18, .25), P(-1.30, -.5), P(-.95, -1.25), P(0, -1.60), P(.95, -1.25), P(1.30, -.5), P(1.18, .25), P(.7, .75), P(-.7, .75)], hair, INK, 2)
    # neck, shoulders, coat
    p.poly([Q(-.36, .8), Q(.36, .8), Q(.42, 1.7), Q(-.42, 1.7)], shade, INK, 1.6)
    w = 2.05 * wide
    p.blob([Q(-.40, 1.42), Q(-w * .72, 1.78), Q(-w, 2.5), Q(-w * 1.06, 6), Q(w * 1.06, 6), Q(w, 2.5), Q(w * .72, 1.78), Q(.40, 1.42)], coat, INK, 2)
    p.poly([Q(-.46, 1.40), Q(0, 2.05), Q(.46, 1.40), Q(.62, 1.9), Q(.10, 4.6), Q(-.10, 4.6), Q(-.62, 1.9)], shirt, INK, 1.5)
    if tie:
        p.poly([Q(-.15, 1.98), Q(.15, 1.98), Q(.11, 2.28), Q(.21, 3.9), Q(0, 4.25), Q(-.21, 3.9), Q(-.11, 2.28)], tie, INK, 1.3)
    p.stroke([Q(-.62, 1.62), Q(-.86, 2.6), Q(-.14, 4.7)], INK, 1.6)
    p.stroke([Q(.62, 1.62), Q(.86, 2.6), Q(.14, 4.7)], INK, 1.6)
    # face
    for e in (-1, 1):
        p.blob([P(e * .92, -.12), P(e * 1.12, -.10), P(e * 1.08, .22), P(e * .90, .32)], skin, INK, 1.5)
    p.blob([P(-.94, -.45), P(-.92, .20), P(-.62, .74), P(-.16, 1.08), P(.16, 1.08), P(.62, .74), P(.92, .20), P(.94, -.45), P(.5, -1.0), P(-.5, -1.0)], skin, INK, 1.8)
    if blush:
        for e in (-1, 1):
            q = P(e * .56, .42)
            p.soft(*q, .30 * k, "#ff7c8c", blush)
            for i in (-1, 0, 1):
                p.stroke([P(e * .56 + i * .11 + .03, .36), P(e * .56 + i * .11 - .03, .47)], "#e8607a", 1.1)
    for e in (-1, 1):
        if shades:
            continue
        if wink and e > 0:
            p.stroke([P(.22, .10), P(.44, .02), P(.66, .12)], INK, 2.4)
        else:
            q = P(e * .44, .08)
            p.dot(*q, .215 * k, .255 * k, "#ffffff")
            p.dot(q[0] - .01 * k, q[1] + .03 * k, .160 * k, .215 * k, eyes)
            p.dot(q[0] - .01 * k, q[1] + .04 * k, .085 * k, .125 * k, INK)
            p.dot(q[0] + .06 * k, q[1] - .06 * k, .055 * k, .065 * k, "#ffffff")
            p.stroke([P(e * .44 - .26, -.02 + .05 * (e < 0)), P(e * .44 - .10, -.17), P(e * .44 + .10, -.17), P(e * .44 + .26, -.02 + .05 * (e > 0))], INK, 2.6)
        p.stroke([P(e * .66, -.36), P(e * .26, -.40)], INK, 1.8)
    if shades:
        for e in (-1, 1):
            p.blob([P(e * .12, -.10), P(e * .74, -.14), P(e * .72, .20), P(e * .42, .34), P(e * .16, .22)], "#2b2636", INK, 1.5)
            p.stroke([P(e * .30 - .08, -.02), P(e * .30 + .10, .16)], "#8f88a6", 1.6)
        p.stroke([P(-.14, -.04), P(.14, -.04)], INK, 2)
    p.stroke([P(.02, .36), P(-.05, .50), P(.03, .52)], shade, 1.6)
    if mouth == "smile":
        p.stroke([P(-.20, .72), P(-.07, .79), P(.09, .79), P(.22, .71)], INK, 1.7)
    elif mouth == "open":
        p.blob([P(-.20, .66), P(.20, .66), P(.13, .86), P(-.13, .86)], "#a53a4c", INK, 1.5)
    else:
        p.stroke([P(-.13, .76), P(.02, .73), P(.14, .77)], INK, 1.7)
    # the hair in front: each lock hangs from the crown to a point
    top = [P(-1.10, -.25), P(-1.16, -.8), P(-.72, -1.38), P(0, -1.58), P(.72, -1.38), P(1.16, -.8), P(1.10, -.25)]
    n = len(locks)
    fringe = []
    for i, (a, b) in enumerate(locks):
        fringe.append(P(a, b))
        if i < n - 1:
            fringe.append(P((a + locks[i + 1][0]) / 2, min(b, locks[i + 1][1]) - .30))
    p.poly([*[(a / S, b / S) for a, b in p.smooth(top)[:len(top) * 8 - 8]], *fringe[::-1]], hair, INK, 1.8)
    light = tuple(min(255, int(v * 1.28 + 16)) for v in Image.new("RGB", (1, 1), hair).getpixel((0, 0)))
    p.stroke([P(-.62, -1.02), P(-.30, -1.17), P(.10, -1.20)], light, 3.2)
    p.stroke([P(.30, -1.17), P(.44, -1.12)], light, 3.0)


def berry(p, x, y, r, turn=0):
    c, s = math.cos(turn), math.sin(turn)
    P = lambda a, b: (x + (a * c - b * s) * r, y + (a * s + b * c) * r)
    p.blob([P(-.8, -.45), P(0, -.62), P(.8, -.45), P(.78, .1), P(.36, .75), P(0, 1.02), P(-.36, .75), P(-.78, .1)], "#f0506a", INK, 1.6)
    for a, b in ((-.4, -.1), (.05, -.2), (.45, -.05), (-.2, .3), (.25, .32), (0, .66)):
        p.dot(*P(a, b), .06 * r, .09 * r, "#ffe08a")
    p.poly([P(-.75, -.72), P(-.2, -.62), P(0, -1.1), P(.2, -.62), P(.75, -.72), P(.3, -.36), P(0, -.12), P(-.3, -.36)], "#5fb56c", INK, 1.4)


def berry_magic():
    p = Page("#ffd9e4", "#c8f0ea")
    rng = random.Random(3)
    for k in range(11):
        a = -1.25 + k * .25
        p.poly([(170, 300), (170 + math.sin(a) * 700, 300 - math.cos(a) * 700), (170 + math.sin(a + .125) * 700, 300 - math.cos(a + .125) * 700)], "#ffe9ee")
    p.soft(170, 300, 150, "#ffffff", 190)
    for x, y, r, t in ((38, 214, 17, -.4), (308, 196, 19, .5), (28, 398, 15, .3), (316, 372, 14, -.5)):
        berry(p, x, y, r, t)
    person(p, 226, 262, 46, "#ffe2cf", "#b98352", "#a5672f", [(-1.08, .10), (-.62, -.30), (-.10, -.42), (.55, -.22), (1.08, .12)], "#51617f", "#ffffff", "#7fb0d8", tilt=-.07, wink=False, wide=1.05)
    person(p, 116, 318, 45, "#ffe6d6", "#41364a", "#5a7a8c", [(-1.10, .16), (-.74, -.14), (-.36, -.02), (.02, -.20), (.42, .02), (.80, -.12), (1.10, .18)], "#7b7f91", "#ffffff", "#e8788c", tilt=.08, blush=150, mouth="wave", wide=.98)
    # He has just turned thirty.
    p.blob([(54, 268), (78, 246), (118, 238), (158, 244), (182, 262), (150, 270), (112, 266), (80, 274)], "#6a58b0", INK, 2)
    p.blob([(82, 252), (98, 206), (122, 172), (150, 158), (142, 180), (148, 210), (154, 250), (118, 244)], "#7a66c6", INK, 2)
    p.poly([(85, 247), (152, 243), (154, 252), (84, 257)], "#ffd766", INK, 1.4)
    p.star(118, 212, 9, "#ffe9a0", 5, .45)
    p.stroke([(36, 470), (66, 382)], "#8a5a3a", 5)
    p.star(69, 372, 20, "#ffd34f", 5, .45, .2)
    for _ in range(26):
        x, y = rng.uniform(10, 330), rng.uniform(120, 420)
        p.star(x, y, rng.uniform(3, 8), rng.choice(("#ffffff", "#fff3b0", "#ffffff")), 4, .22)
    p.words(170, 50, "BERRY", "COOPBL.TTF", 66, "#ff5f86", "#ffffff", 5, 3)
    p.words(178, 106, "MAGIC!", "COOPBL.TTF", 62, "#7a62d0", "#ffffff", 5, -2)
    p.poly([(0, 452), (340, 436), (340, 532), (0, 532)], "#ffffff")
    p.stroke([(0, 452), (340, 436)], "#ff8fab", 3)
    p.words(170, 473, "Thirty Years of Minding My Own Business", "ARLRDBD.TTF", 14.5, "#5a4a86", turn=1.5)
    p.words(170, 496, "Can Make Me a Wizard?!", "ARLRDBD.TTF", 19, "#ff5f86", turn=1.5)
    p.words(306, 518, "1", "COOPBL.TTF", 22, "#7a62d0")
    return p.done()


def eleven_count():
    p = Page("#fdfdfd", "#e6edf2")
    rng = random.Random(8)
    for x, y, r in ((52, 150, 74), (300, 220, 92), (70, 440, 96), (286, 470, 70)):
        p.soft(x, y, r, "#cfe2ee", 120)
    for _ in range(26):
        x, y, r = rng.uniform(0, 340), rng.uniform(90, 530), rng.uniform(5, 21)
        p.dot(x, y, r, r, None, "#a9c6da", 1.2)
        p.dot(x - r * .35, y - r * .38, r * .20, r * .16, "#ffffff", "#c4d9e6", .8)
    person(p, 218, 236, 48, "#f6d9c4", "#6a4a38", "#7b5130", [(-1.10, .02), (-.70, -.46), (-.15, -.62), (.50, -.50), (1.10, .04)], "#2f3a46", "#e8edf0", None, tilt=-.05, wide=1.12)
    person(p, 118, 300, 44, "#ffece2", "#262a3a", "#44546a", [(-1.10, .26), (-.72, .02), (-.30, -.06), (.10, .06), (.52, -.10), (1.10, .22)], "#f7f9fb", "#ffffff", "#8fa9bd", tilt=.06, blush=70, mouth="flat", wide=.95)
    # Gloves. One of them is being taken off, a finger at a time, for the first time in three volumes.
    glove, crease = "#ffffff", "#9fb4c4"
    p.blob([(96, 520), (104, 470), (126, 440), (160, 432), (182, 446), (186, 478), (176, 530)], glove, INK, 2)
    for x, y, a in ((182, 440, -.55), (196, 452, -.32), (202, 468, -.10), (198, 484, .12)):
        c, s = math.cos(a), math.sin(a)
        p.blob([(x + u * c - v * s, y + u * s + v * c) for u, v in ((-24, -8), (22, -8), (30, 0), (22, 8), (-24, 8))], glove, INK, 1.8)
        p.stroke([(x + 4 * c - v * s, y + 4 * s + v * c) for v in (-6, 6)], crease, 1.2)
    p.stroke([(108, 478), (122, 482), (136, 480)], crease, 1.6)
    p.blob([(330, 530), (300, 494), (262, 470), (236, 462), (228, 470), (250, 486), (232, 480), (222, 488), (252, 506), (276, 532)], "#f6d9c4", INK, 2)
    p.words(170, 46, "ELEVEN", "GARABD.TTF", 62, "#1d2433", spread=5)
    p.words(170, 98, "COUNT", "GARABD.TTF", 62, "#1d2433", spread=9)
    for k in range(11):         # and he has counted
        x = 92 + 13 * (k + k // 5 * .7)
        if k % 5 == 4:
            p.stroke([(x - 52, 146), (x - 2, 128)], "#c8283c", 2.6)
        else:
            p.stroke([(x, 127), (x + 1.5, 148)], "#c8283c", 2.6)
    p.words(24, 512, "1", "GARABD.TTF", 26, "#c8283c")
    return p.done()


def levitation():
    p = Page("#2a2f8f", "#ff7fae")
    rng = random.Random(5)
    p.dot(246, 176, 96, 96, "#ffe27a")
    p.dot(246, 176, 84, 84, "#ffeeb0")
    for _ in range(46):
        p.star(rng.uniform(0, 340), rng.uniform(0, 260), rng.uniform(1.5, 4.5), "#ffffff", 4, .25)
    x = -6
    while x < 340:              # the town, a long way down
        w, h = rng.uniform(18, 40), rng.uniform(28, 96)
        p.poly([(x, 532), (x, 532 - h), (x + w, 532 - h), (x + w, 532)], "#3a2a6c")
        for a in range(3):
            for b in range(int(h / 14)):
                if rng.random() < .5:
                    p.poly([(x + 4 + a * w / 3.4, 528 - h + 8 + b * 13), (x + 8 + a * w / 3.4, 528 - h + 8 + b * 13), (x + 8 + a * w / 3.4, 533 - h + 8 + b * 13), (x + 4 + a * w / 3.4, 533 - h + 8 + b * 13)], "#ffd98a")
        x += w + 3
    person(p, 222, 214, 42, "#ffe6d2", "#f2cf6a", "#c8a040", [(-1.12, .34), (-.70, -.10), (-.20, -.34), (.46, -.16), (1.12, .36)], "#f4f1ea", "#30304a", None, tilt=-.06, shades=True, mouth="flat", wide=1.08)
    person(p, 118, 286, 44, "#ffe9dc", "#ff6fae", "#7a4ac8", [(-1.16, .30), (-.80, -.06), (-.46, .08), (-.10, -.18), (.30, .04), (.72, -.16), (1.16, .30)], "#ffb02e", "#ffffff", None, tilt=.10, blush=60, mouth="open", wide=.95)
    # both of them a good way off the ground
    for x, y, r in ((40, 452, 34), (88, 470, 42), (146, 474, 44), (206, 470, 44), (262, 462, 40), (308, 446, 34)):
        p.dot(x, y, r, r * .62, "#fff4fa")
    for x, y, r in ((60, 476, 40), (120, 488, 46), (190, 488, 48), (256, 480, 42)):
        p.dot(x, y, r, r * .55, "#ffd7ea")
    p.stroke([(150, 420), (172, 352)], "#2c2c3c", 8)
    p.dot(176, 338, 13, 15, "#c9ccd8", INK, 2)
    for i in range(4):
        p.stroke([(165, 331 + i * 5), (187, 331 + i * 5)], "#8a8ea2", 1)
    p.blob([(140, 398), (160, 386), (176, 394), (174, 412), (150, 418), (138, 412)], "#ffe9dc", INK, 1.8)
    for x, y, t in ((44, 330, -.2), (306, 330, .25), (292, 92, .1)):
        p.dot(x, y, 7, 5.5, "#ffe14a", INK, 1.4)
        p.stroke([(x + 6, y), (x + 6, y - 26), (x + 17, y - 20)], INK, 2.4)
    p.words(172, 48, "Levi-", "BAUHS93.TTF", 74, "#ffe14a", "#e0246c", 5, 6)
    p.words(176, 108, "tation", "BAUHS93.TTF", 74, "#ffe14a", "#e0246c", 5, 6)
    p.words(294, 508, "vol.1", "BAUHS93.TTF", 26, "#ffffff", "#e0246c", 3)
    return p.done()


if __name__ == "__main__":
    sheet = Image.new("RGB", (1024, 544), "#fff6ea")
    for k, one in enumerate((berry_magic(), eleven_count(), levitation())):
        sheet.paste(one, (1 + k * 341, 6))
    sheet.save(OUT, quality=92)
