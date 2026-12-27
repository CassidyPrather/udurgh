"""Shared/Textures/plates_x.png: the numbers of the front doors, six by four, brass on enamel. 101 to 112 are round the
first gallery and 201 to 212 round the second. Run with any Python that has Pillow."""
import math
import pathlib

from PIL import Image, ImageDraw

OUT = pathlib.Path(__file__).resolve().parents[2] / "Assets/Udurgh/Shared/Textures"
W, H, SS = 170, 128, 4
BRASS, SHADE = "#d9a64e", "#7d5620"
GROUND = ("#1f5b4c", "#143a5c")

# Each numeral in a box one high and .56 wide, y down: lines and arcs (middle, radii, from, to; degrees, clockwise from +x).
A, B = .28, .235
DIGITS = {
    "0": [("arc", (A, A), (B, B), 180, 360), ("line", (A - B, A), (A - B, 1 - A)), ("line", (A + B, A), (A + B, 1 - A)), ("arc", (A, 1 - A), (B, B), 0, 180)],
    "1": [("line", (.10, .20), (A, .045)), ("line", (A, .045), (A, .955))],
    "2": [("arc", (A, A), (B, B), 180, 385), ("line", (.485, .39), (.05, .955)), ("line", (.05, .955), (.53, .955))],
    "3": [("arc", (A, .27), (.215, .225), 190, 450), ("arc", (A, .72), (.235, .235), 270, 530)],
    "4": [("line", (.40, .045), (.02, .70)), ("line", (.02, .70), (.56, .70)), ("line", (.40, .045), (.40, .955))],
    "5": [("line", (.50, .045), (.10, .045)), ("line", (.10, .045), (.075, .46)), ("arc", (.27, .675), (.24, .28), 218, 505)],
    "6": [("line", (.40, .045), (.075, .58)), ("arc", (A, .705), (B, .25), 0, 360)],
    "7": [("line", (.04, .045), (.53, .045)), ("line", (.53, .045), (.20, .955))],
    "8": [("arc", (A, .265), (.205, .22), 0, 360), ("arc", (A, .72), (.235, .235), 0, 360)],
    "9": [("line", (.16, .955), (.485, .42)), ("arc", (A, .295), (B, .25), 0, 360)],
}


def digit(d, c, x, y, h, colour):
    w = .105 * h
    dot = lambda px, py: d.ellipse([px - w / 2, py - w / 2, px + w / 2, py + w / 2], fill=colour)
    for kind, *a in DIGITS[c]:
        if kind == "line":
            points = [(x + px * h, y + py * h) for px, py in a]
        else:
            (cx, cy), (rx, ry), a0, a1 = a
            points = [(x + (cx + rx * math.cos(math.radians(v))) * h, y + (cy + ry * math.sin(math.radians(v))) * h) for v in range(a0, a1 + 1, 3)]
        d.line(points, fill=colour, width=int(w), joint="curve")
        for p in points:
            dot(*p)


def plate(number, ground):
    im = Image.new("RGB", (W * SS, H * SS), ground)
    d = ImageDraw.Draw(im)
    for inset, thick in ((8, 3), (14, 1.2)):
        d.rounded_rectangle([inset * SS, inset * SS, (W - inset) * SS, (H - inset) * SS], (16 - inset / 2) * SS, outline=BRASS, width=int(thick * SS))
    h, step = 57, 41
    for k, c in enumerate(number):
        x, y = W / 2 + (k - 1) * step - .28 * h, (H - h) / 2
        digit(d, c, (x + 1.6) * SS, (y + 1.8) * SS, h * SS, SHADE)
        digit(d, c, x * SS, y * SS, h * SS, BRASS)
    return im.resize((W, H), Image.LANCZOS)


sheet = Image.new("RGB", (1024, 512))
for i in range(24):
    sheet.paste(plate(f"{i // 12 + 1}{i % 12 + 1:02}", GROUND[i // 12]), (i % 6 * W, i // 6 * H))
sheet.save(OUT / "plates_x.png")
