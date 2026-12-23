"""The few pictures with words or numbers on them: the dinner's menu and its fuel gauge."""
import math
import pathlib

from PIL import Image, ImageDraw, ImageFont

OUT = pathlib.Path(__file__).resolve().parents[2] / "Assets/Udurgh/Shared/Textures"
FONTS = "C:/Windows/Fonts/"


def font(name, size):
    try:
        return ImageFont.truetype(FONTS + name, size)
    except OSError:
        return ImageFont.load_default(size)


im = Image.new("RGB", (740, 1022), "#f7efdc")
d = ImageDraw.Draw(im)
d.rectangle([22, 22, 718, 1000], outline="#a07c3a", width=3)
d.rectangle([32, 32, 708, 990], outline="#a07c3a", width=1)
big, mid, small, it = font("georgia.ttf", 50), font("georgiab.ttf", 27), font("georgia.ttf", 20), font("georgiai.ttf", 21)
y = 74
for s, f_, c in (("Dinner for a 2014 sedan", big, "#20332d"), ("eight items, plated on linen", it, "#7a6a4a")):
    d.text((370, y), s, font=f_, fill=c, anchor="mm")
    y += 52
y += 16
for name, note in [("All-season tire steak", "215/55R17, seared until the tread is crisp"), ("Motor oil bisque", "4.4 quarts, with its own dipstick"),
                   ("Buttered lug nut peas", "twenty, five to a wheel; torqued to 80 lb-ft"), ("Spark plug asparagus", "one spear per cylinder, hollandaise"),
                   ("Air filter waffles", "pleated for maximum syrup retention"), ("House 87, by the glass", "the cellar holds 17.2 gallons"),
                   ("Blue coolant spritz", "over ice that has no intention of melting"), ("Brake rotor torte", "vented, cross-drilled, cherry on top")]:
    d.text((370, y), name, font=mid, fill="#20332d", anchor="mm")
    d.text((370, y + 30), note, font=small, fill="#6d624c", anchor="mm")
    y += 87
d.text((370, 936), "Quantities are for the 2.4 L engine.", font=it, fill="#8a2f2a", anchor="mm")
d.text((370, 962), "Cars only: this menu is poisonous to people and pets.", font=it, fill="#8a2f2a", anchor="mm")
im.save(OUT / "menu_x.png", optimize=True)

n = 512
im = Image.new("RGB", (n * 2, n * 2), "#f5ebd0")
d = ImageDraw.Draw(im)
cx, cy = n, n + 90
for i in range(17):
    a = math.radians(-70 + 140 * i / 16)
    r0, r1, w = (300, 372, 9) if i % 8 == 0 else (330, 372, 5) if i % 4 == 0 else (346, 372, 3)
    d.line([cx + math.sin(a) * r0, cy - math.cos(a) * r0, cx + math.sin(a) * r1, cy - math.cos(a) * r1], fill="#a8241c" if i < 2 else "#22231f", width=w * 2)
d.arc([cx - 384, cy - 384, cx + 384, cy + 384], 200, 340, fill="#22231f", width=5)
f_ = font("georgiab.ttf", 120)
d.text((cx - 330, cy - 20), "E", font=f_, fill="#a8241c", anchor="mm")
d.text((cx + 330, cy - 20), "F", font=f_, fill="#22231f", anchor="mm")
# A petrol pump, drawn the way dashboards draw them.
d.rounded_rectangle([cx - 46, cy + 130, cx + 26, cy + 250], 10, fill="#22231f")
d.rectangle([cx - 32, cy + 146, cx + 12, cy + 184], fill="#f5ebd0")
d.line([cx + 26, cy + 200, cx + 48, cy + 200, cx + 48, cy + 236, cx + 64, cy + 236, cx + 64, cy + 160, cx + 44, cy + 138], fill="#22231f", width=9, joint="curve")
im.resize((n, n), Image.LANCZOS).save(OUT / "dial_x.png", optimize=True)
