"""The three pictures on the board that says how to make this the place one arrives in: a library and a gear, a long line going
into a box, and a door with somebody behind it. No words: SignBoards.cs has those.

    python Art/lib/make_homeworld.py
"""
import math
import pathlib

from PIL import Image, ImageDraw

OUT = pathlib.Path(__file__).resolve().parents[2] / "Assets/Udurgh/Shared/Textures/homeworld_x.png"
SS, W, H = 4, 512, 388              # drawn four times too big; three of four cells, each filled from the bottom
NAVY, DEEP, GOLD, DIM, CREAM, TEAL, ROSE = "#16344c", "#0d2233", "#e0ae55", "#a37b38", "#f3e8cf", "#2f8a78", "#cf6552"


class Page:
    def __init__(self):
        self.im = Image.new("RGB", (W * SS, H * SS), NAVY)
        self.d = ImageDraw.Draw(self.im)

    def pts(self, pts):
        return [(x * SS, y * SS) for x, y in pts]

    def line(self, pts, c=GOLD, w=4):
        self.d.line(self.pts(pts), c, round(w * SS), joint="curve")
        for x, y in (pts[0], pts[-1]):
            self.dot(x, y, w / 2, c)

    def poly(self, pts, c):
        self.d.polygon(self.pts(pts), c)

    def box(self, x0, y0, x1, y1, c=None, line=None, w=4, r=6):
        self.d.rounded_rectangle((x0 * SS, y0 * SS, x1 * SS, y1 * SS), r * SS, c, line, round(w * SS))

    def dot(self, x, y, rad, c):
        self.d.ellipse(((x - rad) * SS, (y - rad) * SS, (x + rad) * SS, (y + rad) * SS), c)

    def rays(self, x, y, near, far, n, a0, a1, c=DIM, w=3):
        for i in range(n):
            a = math.radians(a0 + (a1 - a0) * i / (n - 1))
            self.line([(x + math.cos(a) * near, y - math.sin(a) * near), (x + math.cos(a) * far, y - math.sin(a) * far)], c, w)


def gear(p, x, y, rad, teeth, c, hole):
    pts = []
    for i in range(teeth):
        for k, r in ((-.32, .80), (-.20, 1), (.20, 1), (.32, .80)):
            a = 2 * math.pi * (i + k) / teeth
            pts.append((x + math.cos(a) * rad * r, y + math.sin(a) * rad * r))
    p.poly(pts, c)
    p.dot(x, y, rad * .46, hole)
    p.dot(x, y, rad * .20, c)


def library():
    p = Page()
    p.box(34, 40, 478, 348, DEEP, GOLD, 5, 12)
    p.line([(36, 80), (476, 80)], GOLD, 3)
    for i, c in enumerate((ROSE, GOLD, TEAL)):
        p.dot(58 + 22 * i, 60, 6, c)
    for i, w in enumerate((92, 74, 98, 66, 88, 78)):        # what is on the shelf, and the one that is chosen
        y = 104 + 40 * i
        if i == 2:
            p.box(44, y - 14, 192, y + 22, TEAL, None, 1, 6)
        p.box(54, y - 6, 74, y + 14, CREAM if i == 2 else DIM, None, 1, 4)
        p.line([(86, y + 4), (86 + w, y + 4)], CREAM if i == 2 else DIM, 7)
    p.box(204, 160, 344, 328, CREAM, GOLD, 4, 8)            # its menu
    for i, w in enumerate((74, 92, 60, 96)):
        y = 186 + 36 * i
        if i == 3:
            p.box(212, y - 15, 336, y + 17, GOLD, None, 1, 5)
        p.line([(224, y), (224 + w, y)], NAVY, 7)
    gear(p, 411, 222, 58, 9, GOLD, DEEP)
    p.poly([(318, 288), (318, 346), (332, 334), (342, 356), (353, 351), (343, 330), (361, 328)], NAVY)
    p.poly([(322, 298), (322, 337), (333, 327), (343, 347), (347, 345), (337, 324), (351, 323)], "#ffffff")
    return p.im


def paste():
    p = Page()
    p.rays(256, 392, 150, 420, 15, 8, 172, "#1f4460", 5)
    p.box(172, 36, 340, 196, DIM, GOLD, 4, 12)              # a clipboard
    p.box(186, 58, 326, 186, CREAM, None, 1, 4)
    p.box(222, 26, 290, 62, GOLD, None, 1, 8)
    p.dot(256, 38, 6, NAVY)
    for i, w in enumerate((112, 98, 112, 60)):
        p.line([(200, 88 + 26 * i), (200 + w, 88 + 26 * i)], TEAL if i < 3 else DIM, 8)
    p.line([(256, 204), (256, 238)], GOLD, 9)               # down it goes
    p.poly([(230, 234), (282, 234), (256, 264)], GOLD)
    p.box(34, 278, 478, 350, DEEP, GOLD, 6, 10)
    x = 58
    for w in (12, 74, 12, 56, 30, 78, 20):                  # one long line, quotes and all
        p.line([(x, 314), (x + w, 314)], CREAM if w > 12 else ROSE, 11)
        x += w + 17
    p.line([(x + 3, 294), (x + 3, 334)], GOLD, 5)
    return p.im


def usa(p, x, y, k, c):
    """Somebody with ears, sitting up, seen from in front."""
    q = lambda pts: [(x + a * k, y + b * k) for a, b in pts]
    for s in (-1, 1):
        ear = [(6, -78), (3, -110), (8, -140), (16, -150), (23, -138), (24, -108), (18, -76)]
        p.poly(q([(a * s, b) for a, b in ear]), c)
        p.poly(q([(a * s, b) for a, b in ((11, -84), (9, -112), (15, -136), (18, -112), (15, -84))]), ROSE)
    egg = lambda cx, cy, a, b: q([(cx + math.cos(t) * a, cy + math.sin(t) * b) for t in (2 * math.pi * i / 40 for i in range(40))])
    p.poly(egg(0, -26, 34, 38), c)
    p.poly(egg(0, -66, 27, 23), c)
    for s in (-1, 1):
        p.poly(egg(s * 18, 6, 17, 8), c)
        p.poly(egg(s * 10, -69, 3.4, 4.4), NAVY)
        p.line(q([(s * 13, -30), (s * 6, -14)]), DIM, 2.5)
    p.poly(q([(-3.5, -61), (3.5, -61), (0, -57)]), ROSE)


def door():
    p = Page()
    arch = lambda r, up=0: [(256 - r, 352), (256 - r, 178)] + [(256 - r * math.cos(math.pi * i / 40), 178 - r * math.sin(math.pi * i / 40)) for i in range(41)] + [(256 + r, 352)]
    p.poly(arch(150), GOLD)
    p.poly(arch(140), DEEP)
    p.poly(arch(132), GOLD)
    p.poly(arch(126), "#f6d38b")                             # the hall, with its lights on
    p.rays(256, 210, 60, 150, 13, 0, 180, "#e9b75c", 6)
    p.dot(256, 210, 52, "#fbe7b6")
    p.poly([(130, 300), (382, 300), (382, 352), (130, 352)], CREAM)
    for i in range(-5, 6):
        p.line([(256 + i * 14, 301), (256 + i * 34 if abs(i * 34) < 124 else 256 + (124 if i > 0 else -124), 351)], DIM, 2)
    usa(p, 256, 330, 1.05, "#ffffff")
    for s in (-1, 1):                                       # both leaves stand open towards us
        a, b = 256 + s * 128, 256 + s * 212
        p.poly([(a, 116), (b, 82), (b, 372), (a, 352)], TEAL)
        p.poly([(a + s * 14, 136), (b - s * 14, 112), (b - s * 14, 214), (a + s * 14, 220)], "#23695c")
        p.poly([(a + s * 14, 240), (b - s * 14, 236), (b - s * 14, 346), (a + s * 14, 334)], "#23695c")
        p.line([(a, 116), (b, 82), (b, 372), (a, 352), (a, 116)], GOLD, 4)
        p.dot(b - s * 9, 226, 7, GOLD)
    p.line([(30, 372), (482, 372)], GOLD, 5)
    return p.im


sheet = Image.new("RGB", (1024, 1024), NAVY)
for i, make in enumerate((library, paste, door)):
    x, y = i % 2 * 512, i // 2 * 512
    im = make().resize((W, H), Image.LANCZOS)
    sheet.paste(im.resize((W, 512 - H)).crop((0, 0, W, 1)).resize((W, 512 - H)), (x, y))      # so that nothing else bleeds in from above
    sheet.paste(im, (x, y + 512 - H))
OUT.parent.mkdir(parents=True, exist_ok=True)
sheet.save(OUT)
print(OUT)
