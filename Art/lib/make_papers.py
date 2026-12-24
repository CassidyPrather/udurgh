"""Rooms/CerisMoon/Textures/papers_x.jpg: the paper trail of one cat bed. Six sheets, three by two, printed on the
sort of printer that forms are printed on. CerisMoon.py pins them up.
Run with any Python that has numpy and Pillow."""
import math
import pathlib
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from make_arcade import FONT, letters

OUT = pathlib.Path(__file__).resolve().parents[2] / "Assets/Udurgh/Rooms/CerisMoon/Textures"
FONT.update({"?": "01110 10001 00001 00110 00100 00000 00100", "'": "1 1 0 0 0 0 0", ":": "0 1 0 0 0 1 0", ",": "00 00 00 00 00 01 10",
             "(": "01 10 10 10 10 10 01", ")": "10 01 01 01 01 01 10", "[": "11 10 10 10 10 10 11", "]": "11 01 01 01 01 01 11",
             "/": "00001 00001 00010 00100 01000 10000 10000", "_": "00000 00000 00000 00000 00000 00000 11111"})
rng = random.Random(704)
W, H, S = 340, 510, 2
INK, BLUE, RED = "#2b2f45", "#2c4fa8", "#c2303f"


def wide(text, k):
    return sum(len(FONT[c].split()[0]) + 1 for c in text) * k - k


def typed(im, text, x, y, k=2.2, colour=INK, centre=False):
    """Struck a pin at a time, and not every pin strikes as hard."""
    d = ImageDraw.Draw(im)
    if centre:
        x -= wide(text, k) / 2
    x, y, k = x * S, y * S, k * S
    for c in text:
        rows = FONT[c].split()
        for j, row in enumerate(rows):
            for i, on in enumerate(row):
                if on == "1":
                    r = k * rng.uniform(.50, .60)
                    X, Y = x + (i + .5) * k, y + (j + .5) * k
                    d.ellipse([X - r, Y - r, X + r, Y + r], colour)
        x += (len(rows[0]) + 1) * k


def pen(im, text, x, y, high, colour=BLUE, lean=.22, tilt=3):
    """By hand, with a felt pen."""
    m = letters(text, int(high * S * 11 / 7))
    m = m.transform((int(m.width + m.height * lean), m.height), Image.AFFINE, (1, lean, -m.height * lean, 0, 1, 0), Image.BICUBIC)
    m = m.rotate(tilt, expand=True, resample=Image.BICUBIC)
    im.paste(colour, (int(x * S), int(y * S)), m)


def stamp(im, lines, x, y, tilt, colour=RED, k=3.4):
    """A rubber stamp, unevenly inked."""
    w = max(wide(t, k) for t in lines) + 26
    h = len(lines) * (7 * k + 9) + 17
    m = Image.new("RGB", (int(w * S), int(h * S)), "#ffffff")
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([3, 3, w * S - 4, h * S - 4], 9 * S, None, "#000000", 3 * S)
    for i, t in enumerate(lines):
        typed(m, t, w / 2, 13 + i * (7 * k + 9), k, "#000000", True)
    m = ImageChops.invert(m.convert("L")).filter(ImageFilter.GaussianBlur(.8))
    worn = Image.effect_noise(m.size, 90).filter(ImageFilter.GaussianBlur(3)).point(lambda v: 255 if v > 112 else 150)
    m = ImageChops.multiply(m, worn).point(lambda v: int(v * .88)).rotate(tilt, expand=True, resample=Image.BICUBIC)
    im.paste(colour, (int(x * S - m.width / 2), int(y * S - m.height / 2)), m)


def paw(im, x, y, r, colour=INK):
    d = ImageDraw.Draw(im)
    x, y, r = x * S, y * S, r * S
    d.ellipse([x - r, y - r * .72, x + r, y + r * .86], colour)
    for a, q in ((-52, .42), (-18, .48), (18, .48), (52, .42)):
        u, v = x + math.sin(math.radians(a)) * r * 1.55, y - math.cos(math.radians(a)) * r * 1.5 + r * .15
        d.ellipse([u - r * q * .8, v - r * q, u + r * q * .8, v + r * q], colour)


def sheet(title, number, tint="#fbf6e9"):
    im = Image.new("RGB", (W * S, H * S), tint)
    d = ImageDraw.Draw(im)
    d.rectangle([14 * S, 14 * S, (W - 14) * S, (H - 14) * S], None, INK, S)
    d.rectangle([14 * S, 14 * S, (W - 14) * S, 62 * S], INK)
    typed(im, title, W / 2, 30, min(2.9, 292 / (wide(title, 1))), tint, True)
    typed(im, number, W - 22 - wide(number, 1.4), H - 32, 1.4, INK)
    return im


def rows(im, lines, y=84, step=31, k=2.05):
    d = ImageDraw.Draw(im)
    for i, t in enumerate(lines):
        if t:
            typed(im, t, 26, y + i * step, k)
            d.line([(26 * S, (y + i * step + 20) * S), ((W - 26) * S, (y + i * step + 20) * S)], "#c9c2b0", S)


def dibs():
    im = sheet("CLAIM OF DIBS", "FORM 7-04")
    rows(im, ["CLAIMANT:", "ITEM: ONE (1) CAT BED", "WHERE: CERI'S ROOM", "", "DID YOU ADD IT?", "    [ ] YES    [ ] NO", "", "DIBS?", "    [ ] YES    [ ] NO"])
    pen(im, "NIMBLECAT", 122, 68, 17)
    pen(im, "X", 128, 226, 20)
    pen(im, "X", 42, 319, 20)
    stamp(im, ["DIBS", "UPHELD"], 210, 425, 11)
    return im


def objection():
    im = sheet("OBJECTION", "FORM 7-08", "#fdeef3")
    rows(im, ["FROM: THE LANDLORD (CERI)", "", "IF IT IS IN MY ROOM,", "DON'T I GET TO PICK?", "", "RULING:", "NORMALLY, YES.", "BUT DIBS WAS CALLED."])
    stamp(im, ["NOTED"], 170, 392, -9)
    pen(im, "CERI", 206, 432, 20, "#c4487a")
    return im


def eviction():
    im = sheet("NOTICE OF EVICTION", "FORM 7-09", "#fff3c9")
    rows(im, ["TO: NIMBLECAT", "FROM: CERI", "PREMISES: ONE CAT BED", "", "GROUNDS:", "IT BECOMES", "A WHOLE THING", "", "SERVED ON: __________"])
    stamp(im, ["NEVER", "FILED"], 172, 420, 14, k=4.2)
    return im


def vacate():
    im = sheet("NOTICE TO VACATE", "FORM 7-12", "#e9f6ee")
    rows(im, ["THE TENANT, NIMBLECAT,", "HAS BEEN OFFERED A WHOLE", "ROOM AND IS MOVING OUT.", "", "FORWARDING ADDRESS:", "", "", "SIGNED:"])
    pen(im, "TO BE DRAWN", 40, 226, 18)
    pen(im, "YIPPEE!", 60, 402, 26, "#d9772b", tilt=9)
    paw(im, 178, 318, 21)
    return im


def deposit():
    im = sheet("SECURITY DEPOSIT", "FORM 7-13")
    rows(im, ["HELD:      ONE TOY MOUSE", "LESS FUR:  ALL OF IT", "", "FINDING:", "WHAT WAS CLAIMED WAS", "NOT A CAT BED. IT WAS", "A WISHING POOL.", "A CAT BED HAS SINCE", "BEEN PROVIDED."])
    stamp(im, ["IN", "DISPUTE"], 175, 428, -8, "#5a3fa0")
    return im


def fratal():
    im = Image.new("RGB", (W * S, H * S), "#f4f0e6")
    d = ImageDraw.Draw(im)
    d.rectangle([10 * S, 10 * S, (W - 10) * S, (H - 10) * S], None, "#1b1b22", 9 * S)
    typed(im, "IN MEMORY OF", W / 2, 66, 2, INK, True)
    typed(im, "FRATAL'S CLAIM", W / 2, 100, 3.3, INK, True)
    typed(im, "TO THE CAT BED", W / 2, 142, 2.6, INK, True)
    typed(im, "7:07 - 7:07", W / 2, 186, 1.9, INK, True)
    # a candle for the claim
    d.rounded_rectangle([150 * S, 300 * S, 190 * S, 420 * S], 6 * S, "#e8dcc0", INK, S)
    d.line([(170 * S, 300 * S), (170 * S, 284 * S)], INK, 2 * S)
    d.polygon([(170 * S, 236 * S), (182 * S, 268 * S), (170 * S, 288 * S), (158 * S, 268 * S)], "#f0a33c")
    d.ellipse([163 * S, 262 * S, 177 * S, 286 * S], "#ffe9a8")
    typed(im, "FRATAL IS FINE", W / 2, 450, 2, INK, True)
    return im


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    whole = Image.new("RGB", (1024, 1024), "#fbf6e9")
    for k, make in enumerate((dibs, objection, eviction, vacate, deposit, fratal)):
        im = make().resize((W, H), Image.LANCZOS)
        whole.paste(im, (k % 3 * 341, k // 3 * 512))
    whole.save(OUT / "papers_x.jpg", quality=90)
    print("papers_x.jpg", whole.size)
