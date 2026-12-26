"""Shared/Textures/arcade_big_x.jpg: what is painted on the arcade machines and what is on their screens, five of each
on one sheet. Commons.py knows where each one is (see AT). The games are ours; the lettering is drawn here.
Run with any Python that has numpy and Pillow."""
import math
import pathlib
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

OUT = pathlib.Path(__file__).resolve().parents[2] / "Assets/Udurgh/Shared/Textures"
rng = random.Random(1983)
W, H = 2048, 1024
# left, top, width, height: screens in the top row, then signs, then control panels.
SCREEN = [(k * 409, 0, 408, 306) for k in range(5)]
SIGN = [((k % 3) * 682, 308 + (k // 3) * 188, 680, 186) for k in range(5)]
DECK = [(k * 409, 684, 408, 172) for k in range(5)]
CARD = (1364, 496, 680, 186)

FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01111 10000 10000 10000 10000 10000 01111", "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111", "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01111 10000 10000 10011 10001 10001 01111", "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "111 010 010 010 010 010 111", "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001", "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 11001 10101 10101 10011 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101", "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110", "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110", "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 11011 10001", "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100", "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10011 10101 10101 10101 11001 01110", "1": "010 110 010 010 010 010 111",
    "2": "01110 10001 00001 00110 01000 10000 11111", "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "01110 10000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 00100 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00001 01110",
    "-": "000 000 000 111 000 000 000", ".": "0 0 0 0 0 0 1", "!": "1 1 1 1 1 0 1", " ": "00 00 00 00 00 00 00",
}
SPRITES = dict(
    rabbit=("..#..#..", "..#..#..", "..#..#..", ".######.", ".#o##o#.", ".######.", "..####..", "...##..."),
    heart=(".##..##.", "########", "#o######", "########", ".######.", "..####..", "...##...", "........"),
    star=("...##...", "...##...", "########", ".######.", "..####..", ".######.", ".##..##.", "........"),
    carrot=("....o.o.", ".....oo.", "...##oo.", "..####..", "..####..", ".###....", ".##.....", "#......."),
    moon=("..####..", ".###....", "###...o.", "###.....", "###.....", ".###..#.", "..#####.", "........"),
    beetle=("#......#", ".#.##.#.", "..####..", "#.#oo#.#", ".######.", "#.####.#", ".#.##.#.", "#......#"))
CORAL, BLUE, GOLD, MINT, PINK, CREAM = "#f0725a", "#5b8fe0", "#efb63f", "#66d8b8", "#f58ab4", "#fff3dc"
# what, its name, its colour, a second colour, a dark
GAMES = (("carrot", "CARROT PATROL", CORAL, "#ffd34d", "#2b1030"), ("moon", "MOON HOP", BLUE, "#ffe6a0", "#0d1238"),
         ("rabbit", "BURROW", GOLD, "#ff7a4a", "#33180c"), ("star", "WISHING HOUR", MINT, "#ffe14d", "#0a2a33"),
         ("heart", "HEARTHROB", PINK, "#fff0a8", "#3a0d34"))


def small(d, text, x, y, fill, centre=False):
    """Letters a dot to the pixel, for a screen."""
    if centre:
        x -= sum(len(FONT[c].split()[0]) + 1 for c in text) // 2
    for c in text:
        rows = FONT[c].split()
        for j, row in enumerate(rows):
            for i, on in enumerate(row):
                if on == "1":
                    d.point((x + i, y + j), fill)
        x += len(rows[0]) + 1


def stamp(d, name, x, y, colour, other, k=1):
    for j, row in enumerate(SPRITES[name]):
        for i, ch in enumerate(row):
            if ch != ".":
                d.rectangle([x + i * k, y + j * k, x + i * k + k - 1, y + j * k + k - 1], colour if ch == "#" else other)


def screen(what, name, a, b, dark):
    """A game being played, 136 dots by 102."""
    im = Image.new("RGB", (136, 102), "#05060e")
    d = ImageDraw.Draw(im)
    for _ in range(46):
        d.point((rng.randrange(4, 132), rng.randrange(12, 96)), rng.choice(("#445", "#668", "#99b", a)))
    if what == "carrot":
        for j in range(4):
            for i in range(9 - (j % 2)):
                if rng.random() < .86:
                    stamp(d, "carrot", 14 + i * 12 + (j % 2) * 6, 18 + j * 11, ("#ff8a3c", "#ff5f4a", "#ffb03c", "#ff8a3c")[j], "#58d06a")
        stamp(d, "rabbit", 62, 86, CREAM, "#ff5f7a")
        for y in (54, 66, 76):
            d.line([(66, y), (66, y + 4)], "#ffffff")
        for x, y in ((36, 66), (97, 72)):
            d.line([(x, y), (x + 2, y + 3), (x, y + 6)], "#ff5f4a")
        for x in (22, 58, 94):
            for i in range(18):
                for j in range(6):
                    if rng.random() < .8 and not (6 < i < 11 and j > 3):
                        d.point((x + i, 78 + j), "#58d06a")
    elif what == "moon":
        pts = [(0, 90)]
        while pts[-1][0] < 136:
            pts.append((pts[-1][0] + rng.randrange(7, 15), rng.randrange(74, 92)))
        d.polygon([*pts, (136, 102), (0, 102)], "#0b1030")
        d.line(pts, a)
        d.line([(58, 80), (80, 80)], "#ffe6a0", 2)
        d.ellipse([92, 16, 118, 42], "#ffe6a0")
        d.ellipse([99, 13, 124, 37], "#05060e")
        stamp(d, "rabbit", 64, 46, CREAM, "#5b8fe0")
        for i in range(7):
            d.point((68 + rng.randrange(-2, 3), 57 + i * 2), "#ff9d4d")
        d.arc([20, 34, 108, 120], 200, 262, "#334a8a")
        small(d, "FUEL", 6, 14, "#7fb0ff")
        d.rectangle([30, 16, 54, 19], "#7fb0ff")
    elif what == "rabbit":
        for y, c in ((20, "#8a4a20"), (46, "#6e3818"), (72, "#542a12")):
            d.rectangle([0, y, 136, 102], c)
        for _ in range(170):
            d.point((rng.randrange(136), rng.randrange(22, 102)), rng.choice(("#a5602c", "#442010")))
        for path in ([(20, 20), (20, 50), (62, 50), (62, 78), (112, 78)], [(62, 50), (100, 50), (100, 32)], [(20, 50), (20, 90), (44, 90)]):
            d.line(path, "#05060e", 10, joint="curve")
            for x, y in path:
                d.ellipse([x - 5, y - 5, x + 4, y + 4], "#05060e")
        d.rectangle([0, 18, 136, 20], "#58b04a")
        stamp(d, "rabbit", 58, 60, CREAM, "#ff5f7a")
        stamp(d, "beetle", 103, 74, "#ff5a4a", "#ffffff")
        stamp(d, "beetle", 96, 30, "#9a6cff", "#ffffff")
        for x, y in ((36, 85), (76, 28), (118, 56), (40, 30), (84, 88)):
            stamp(d, "carrot", x, y, "#ff8a3c", "#58d06a")
    elif what == "star":
        for i in range(12):
            x, y = rng.randrange(10, 122), rng.randrange(16, 74)
            stamp(d, "star", x, y, ("#ffe14d", a, "#ff8ac0")[i % 3], CREAM)
            for k in range(1, 5):
                d.point((x + 3 + k * 2, y - k * 2), "#8a8250")
        d.ellipse([44, 86, 92, 98], a)
        d.ellipse([48, 87, 88, 95], "#0a2a33")
        stamp(d, "rabbit", 64, 80, CREAM, "#66d8b8")
        small(d, "X12", 98, 80, "#ffe14d")
    else:
        for j in range(5):
            for i in range(11):
                if rng.random() < (.98, .95, .9, .7, .45)[j]:
                    stamp(d, "heart", 14 + i * 10, 18 + j * 9, ("#ff4f7a", "#ff7ab0", "#ffb0d0", "#c98aff", "#7fa8ff")[j], CREAM)
        d.rectangle([52, 93, 76, 96], CREAM)
        d.rectangle([80, 74, 82, 76], "#ffffff")
        for k in range(1, 5):
            d.point((81 - k * 3, 75 + k * 4), "#776")
        d.line([(9, 14), (9, 102)], "#6a4a8a")
        d.line([(127, 14), (127, 102)], "#6a4a8a")
        d.line([(9, 14), (127, 14)], "#6a4a8a")
    d.rectangle([0, 0, 136, 10], "#05060e")
    small(d, "1UP", 6, 2, "#ff5a5a")
    small(d, f"{rng.randrange(100, 999) * 10:05d}", 26, 2, "#ffffff")
    small(d, "HI", 78, 2, "#ff5a5a")
    small(d, f"{rng.randrange(2000, 6000) * 10:05d}", 92, 2, "#ffffff")
    # What a picture tube does to it: dots with a little glow, darker between the lines, dark at the corners.
    big = im.resize((408, 306), Image.NEAREST)
    big = ImageChops.screen(big, big.filter(ImageFilter.GaussianBlur(4)).point(lambda v: int(v * .55)))
    px = np.asarray(big, float)
    y, x = np.mgrid[0:306, 0:408]
    px *= (.86 + .14 * (y % 3 != 2))[..., None]
    u, v = abs(x / 407 * 2 - 1), abs(y / 305 * 2 - 1)
    px *= (1 - .35 * (u ** 4 + v ** 4) / 2)[..., None]
    out = np.clip(1 - ((np.clip(u - .86, 0, 1) / .14) ** 2 + (np.clip(v - .82, 0, 1) / .18) ** 2), 0, .06) / .06
    return Image.fromarray(np.uint8(np.clip(px * out[..., None], 0, 255)))


def letters(text, high):
    """Fat round letters as a mask: the dots of a screen, run together."""
    k = 24
    wide = sum(len(FONT[c].split()[0]) + (1 if c != " " else 0) for c in text) * k
    m = Image.new("L", (wide + 4 * k, 11 * k))
    d = ImageDraw.Draw(m)
    x = 2 * k
    for c in text:
        rows = FONT[c].split()
        cell = lambda i, j: 0 <= j < 7 and 0 <= i < len(rows[0]) and rows[j][i] == "1"
        for j in range(7):
            for i in range(len(rows[0])):
                if cell(i, j):
                    X, Y = x + i * k, 2 * k + j * k
                    d.rectangle([X - 4, Y - 4, X + k + 3, Y + k + 3], 255)
                    # Close the notch where two dots meet at their corners.
                    for s in (-1, 1):
                        if cell(i + s, j + 1) and not cell(i + s, j) and not cell(i, j + 1):
                            q = X + (k if s > 0 else 0)
                            d.polygon([(q - 14, Y + k), (q, Y + k - 14), (q + 14, Y + k), (q, Y + k + 14)], 255)
        x += (len(rows[0]) + (1 if c != " " else 0)) * k
    m = m.filter(ImageFilter.GaussianBlur(8)).point(lambda v: 255 if v > 118 else 0)
    w = int(m.width * high / m.height)
    return m.resize((w, high), Image.LANCZOS)


def across(size, top, bottom):
    a, b = (np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], float) for c in (top, bottom))
    t = np.linspace(0, 1, size[1])[:, None, None]
    return Image.fromarray(np.uint8(np.broadcast_to(a + (b - a) * t, (size[1], size[0], 3))))


def burst(d, x, y, n, r, colour, w, h):
    for k in range(n):
        a0, a1 = k / n * math.tau, (k + .5) / n * math.tau
        d.polygon([(x, y), (x + r * math.cos(a0), y + r * math.sin(a0)), (x + r * math.cos(a1), y + r * math.sin(a1))], colour)


def title(im, text, box, a, b, dark):
    """The name of the game: leaning, on its own shadow, lit from above."""
    x0, y0, w, h = box
    m = letters(text, h)
    lean = .16
    m = m.transform((int(m.width + h * lean), h), Image.AFFINE, (1, lean, -h * lean, 0, 1, 0), Image.BICUBIC)
    if m.width > w:
        m = m.resize((w, int(h * (w / m.width) ** .45)), Image.LANCZOS)
    X, Y = x0 + (w - m.width) // 2, y0 + (h - m.height) // 2
    fat = m.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(1))
    for k in range(9, 0, -1):
        im.paste(dark, (X + k // 2, Y + k), fat)
    im.paste(CREAM, (X, Y), fat)
    edge = m.filter(ImageFilter.MaxFilter(3))
    im.paste(dark, (X, Y), edge)
    im.paste(across(m.size, b, a), (X, Y), m)
    shine = ImageChops.subtract(m, ImageChops.offset(m, 2, 3))
    im.paste("#ffffff", (X, Y), shine.point(lambda v: int(v * .7)))


def sign(what, name, a, b, dark):
    S = 2
    im = across((680 * S, 186 * S), dark, a)
    d = ImageDraw.Draw(im)
    burst(d, 340 * S, 225 * S, 26, 900, tuple(int(c * .55 + e * .45) for c, e in zip(_rgb(dark), _rgb(a))), 680, 186)
    im = Image.blend(across((680 * S, 186 * S), dark, a), im, .75)
    d = ImageDraw.Draw(im)
    for _ in range(60):
        x, y, r = rng.randrange(680 * S), rng.randrange(80 * S), rng.choice((1, 1, 2, 3))
        d.ellipse([x - r, y - r, x + r, y + r], CREAM)
    for s in (0, 1):
        for k in range(3):
            at = (16 + k * 5 + s * (680 - 122)) * S
            stamp(d, what, at, (42 + k * 5) * S, (dark, a, CREAM)[k] if k < 2 else b, CREAM, 10 * S)
    title(im, name, (122 * S, 14 * S, 436 * S, 156 * S), a, b, dark)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 680 * S - 1, 186 * S - 1], outline=dark, width=5 * S)
    return im.resize((680, 186), Image.LANCZOS)


def _rgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def deck(what, name, a, b, dark):
    """The printed film over the controls. The stick is a quarter in from the left, the buttons right of the middle."""
    S = 3
    im = Image.new("RGB", (408 * S, 172 * S), dark)
    d = ImageDraw.Draw(im)
    for k, c in enumerate((a, b, a)):
        y = (126 + k * 15) * S
        d.line([(0, y), (128 * S, y), (186 * S, y - 58 * S), (408 * S, y - 58 * S)], c, (10, 5, 3)[k] * S, joint="curve")
    d.ellipse([(100 - 46) * S, (84 - 46) * S, (100 + 46) * S, (84 + 46) * S], dark, a, 4 * S)
    for k in range(4):
        q = k * math.pi / 2
        x, y = 100 + 36 * math.cos(q), 84 + 36 * math.sin(q)
        t = [(x + 6 * math.cos(q + e), y + 6 * math.sin(q + e)) for e in (0, 2.2, -2.2)]
        d.polygon([(u * S, v * S) for u, v in t], b)
    d.rounded_rectangle([222 * S, 34 * S, 384 * S, 158 * S], 26 * S, dark, a, 4 * S)
    im = im.resize((408, 172), Image.LANCZOS)

    def word(text, x, y, k, c):
        t = Image.new("L", (sum(len(FONT[q].split()[0]) + 1 for q in text), 7))
        small(ImageDraw.Draw(t), text, 0, 0, 255)
        t = t.resize((t.width * k, 7 * k), Image.NEAREST)
        im.paste(c, (x - t.width // 2, y), t)
    word("MOVE", 100, 18, 2, CREAM)
    word({"carrot": "FIRE", "moon": "HOP", "rabbit": "DIG", "star": "WISH", "heart": "THROB"}[what], 303, 138, 2, CREAM)
    word("1P", 178, 8, 2, CREAM)
    word("2P", 230, 8, 2, CREAM)
    return im


def card():
    """Two instruction cards. The first one is true."""
    im = Image.new("RGB", (680, 142), "#14161f")
    d = ImageDraw.Draw(im)
    for x, lines in ((0, ("HOW TO PLAY", "CLICK TO BEGIN", "KEYS OR STICK", "JUMP TO LEAVE")), (340, ("BONUS RABBIT", "AT 10000", "AND NEVER", "AGAIN"))):
        d.rounded_rectangle([x + 8, 8, x + 330, 133], 10, "#f3e6c8")
        for k, t in enumerate(lines):
            z = Image.new("L", (sum(len(FONT[q].split()[0]) + 1 for q in t), 7))
            small(ImageDraw.Draw(z), t, 0, 0, 255)
            z = z.resize((z.width * 3, 21), Image.NEAREST)
            im.paste("#b03a2e" if k == 0 else "#20222c", (x + 169 - z.width // 2, 20 + k * 28), z)
    return im


if __name__ == "__main__":
    sheet = Image.new("RGB", (W, H), "#14161f")
    for k, game in enumerate(GAMES):
        sheet.paste(screen(*game), SCREEN[k][:2])
        sheet.paste(sign(*game), SIGN[k][:2])
        sheet.paste(deck(*game), DECK[k][:2])
    sheet.paste(card(), CARD[:2])
    sheet.save(OUT / "arcade_big_x.jpg", quality=90)
    print("arcade_big_x.jpg", sheet.size)
