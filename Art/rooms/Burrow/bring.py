"""Fetches and draws what the burrow is papered with. Run once, by hand; what it writes is kept.

    uv run --with pillow --with numpy Art/rooms/Burrow/bring.py          the pictures and the sounds (wants ffmpeg)
    blender -b --factory-startup -P Art/rooms/Burrow/models.py           the vegetables, and the sheet they wear

From the CC0 library: Poly Haven's textures, BigSoundBank's sounds. The hares are drawn here."""
import io
import json
import math
import os
import pathlib
import random
import subprocess
import tempfile
import urllib.parse
import urllib.request

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

REPO = pathlib.Path(__file__).resolve().parents[3]
OUT = REPO / "Assets/Udurgh/Rooms/Burrow"
LIBRARY = os.environ.get("UDURGH_CC0", "http://cc0.cor.home")
rng = random.Random(12)


def get(path):
    return urllib.request.urlopen(f"{LIBRARY}/{urllib.parse.quote(path)}", timeout=60).read()


def index(pack):
    d = json.loads(get(f"index/by-pack/{pack}.json"))
    return {i["id"].split("/")[-1]: i for i in (d if isinstance(d, list) else d["items"])}


# -- Poly Haven, made smaller ---------------------------------------------------------------------------------
def textures():
    all_ = index("polyhaven-textures")
    for name, ours, side, relief in (("excavated_soil_wall", "earth_wall", 1024, True), ("slate_floor_02", "flags", 1024, True), ("oak_veneer_01", "veneer", 1024, False), ("brick_wall_006", "brickwork", 512, True)):
        deps = all_[name]["formats"]["gltf"]["deps"]
        for key, tail in (("_diff_", "_c"), ("_nor_gl_", "_n")):
            if tail == "_n" and not relief:
                continue
            im = Image.open(io.BytesIO(get(next(d for d in deps if key in d)))).convert("RGB").resize((side, side), Image.LANCZOS)
            if ours == "earth_wall" and tail == "_c":  # it is a red sort of place. Ours is brown
                a = np.asarray(im).astype(float)
                grey = a.mean(2, keepdims=True)
                im = Image.fromarray(np.clip((a * .55 + grey * .45) * np.array([1.12, 1.0, .88]) * 1.15, 0, 255).astype("uint8"))
            if ours == "flags" and tail == "_c":  # and slate that has been scrubbed
                a = np.asarray(im).astype(float)
                a = a * .45 + a.mean(2, keepdims=True) * .55
                im = Image.fromarray(np.clip((a - a.mean()) * 1.5 + np.array([168, 158, 142]), 0, 255).astype("uint8"))
            im.save(OUT / "Textures" / f"{ours}{tail}.jpg", quality=88)


# -- drawing --------------------------------------------------------------------------------------------------
def curve(points, steps=10):
    """A smooth closed line through points. One said twice running is a corner."""
    n, out = len(points), []
    for i in range(n):
        p0, p1, p2, p3 = (points[(i + k) % n] for k in (-1, 0, 1, 2))
        if p1 == p2:
            continue
        for s in range(steps):
            t = s / steps
            out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    return out


LEAPS = [[(.945, .425), (.90, .365), (.845, .335), (.80, .335), (.765, .365), (.70, .385), (.60, .365), (.46, .345), (.33, .365), (.235, .415), (.195, .455), (.165, .53), (.10, .605), (.035, .655), (.02, .685), (.05, .700), (.125, .665),
          (.215, .610), (.285, .585), (.37, .575), (.50, .590), (.62, .585), (.70, .575), (.76, .625), (.84, .690), (.905, .725), (.935, .715), (.915, .690), (.855, .635), (.80, .560), (.785, .510), (.83, .495), (.90, .485), (.94, .460)],
         [(.80, .365), (.745, .315), (.66, .245), (.585, .205), (.555, .205), (.575, .245), (.64, .310), (.72, .365), (.775, .390)],
         [(.84, .350), (.795, .280), (.72, .195), (.65, .150), (.62, .150), (.635, .190), (.70, .275), (.77, .350), (.815, .375)],
         [(.215, .425), (.17, .375), (.125, .375), (.12, .415), (.155, .445), (.205, .450)],
         [(.69, .56), (.72, .64), (.78, .715), (.845, .770), (.875, .765), (.86, .735), (.80, .670), (.755, .585)],
         [(.27, .50), (.20, .585), (.13, .690), (.075, .745), (.065, .775), (.095, .780), (.165, .725), (.26, .635), (.33, .585)]]
SITS = [[(.775, .385), (.745, .325), (.695, .285), (.63, .275), (.575, .300), (.535, .355), (.50, .430), (.42, .500), (.33, .585), (.265, .690), (.250, .800), (.285, .880), (.36, .915), (.48, .920), (.60, .920), (.625, .900), (.60, .875), (.54, .862), (.585, .800), (.605, .730),
         (.625, .800), (.630, .870), (.640, .915), (.70, .920), (.735, .905), (.715, .875), (.690, .860), (.695, .740), (.690, .620), (.675, .530), (.670, .480), (.71, .465), (.760, .440)],
        [(.600, .310), (.555, .240), (.520, .140), (.515, .060), (.535, .040), (.565, .075), (.605, .170), (.640, .285)],
        [(.650, .300), (.635, .210), (.645, .110), (.670, .035), (.690, .030), (.705, .070), (.705, .170), (.690, .290)],
        [(.265, .800), (.215, .775), (.180, .800), (.185, .850), (.230, .875), (.285, .860)]]
CARROT = [(.30, .24), (.42, .22), (.50, .26), (.52, .34), (.60, .50), (.72, .72), (.86, .93), (.86, .93), (.66, .80), (.44, .64), (.29, .48), (.25, .34)]
TOPS = [[(.34, .30), (.30, .18), (.18, .06), (.10, .04), (.12, .12), (.24, .24)], [(.36, .28), (.38, .14), (.34, .03), (.42, .02), (.47, .12), (.42, .27)], [(.32, .32), (.18, .30), (.05, .24), (.02, .30), (.12, .37), (.28, .37)]]


def put(d, shapes, box, fill, flip=False):
    x, y, w, h = box
    for s in shapes:
        d.polygon([(x + (1 - u if flip else u) * w, y + v * h) for u, v in curve(s)], fill=fill)


def clover(d, x, y, size, fill, turn=0, leaves=3, vein=None):
    for k in range(leaves):
        a = turn + 2 * math.pi * k / leaves
        c, s = math.cos(a), math.sin(a)
        heart = [(0, 0), (0, 0), (.34, .42), (.78, .52), (1, .26), (.86, 0), (1, -.26), (.78, -.52), (.34, -.42)]
        d.polygon([(x + (u * c - v * s) * size, y + (u * s + v * c) * size) for u, v in curve(heart)], fill=fill)
        if vein:
            d.line([(x + c * size * .12, y + s * size * .12), (x + c * size * .72, y + s * size * .72)], fill=vein, width=max(2, round(size * .07)))


def shade(im, how, seed=1):
    """The unevenness of anything done by hand."""
    n = np.random.default_rng(seed)
    a = np.asarray(im).astype(float)
    h, w = a.shape[:2]
    soft = np.asarray(Image.fromarray((n.random((max(2, h // 40), max(2, w // 40))) * 255).astype("uint8")).resize((w, h), Image.BICUBIC)).astype(float) / 255 - .5
    fine = n.random((h, w)) - .5
    return Image.fromarray(np.clip(a * (1 + how * soft[..., None] * 1.6 + how * .5 * fine[..., None]), 0, 255).astype("uint8"))


S = 4  # drawn four times as large, and brought down


def tile(kind, flip=False):
    """Tin glaze, and blue put on with a brush."""
    side = 256 * S
    im = Image.new("RGB", (side, side), "#ece8da")
    d = ImageDraw.Draw(im)
    ink, pale = "#27486f", "#7f9cbb"
    m = side * .5
    for x, y, a in ((0, 0, .785), (1, 0, 2.356), (1, 1, 3.927), (0, 1, 5.498)):
        cx, cy = side * (.02 + .96 * x), side * (.02 + .96 * y)
        clover(d, cx, cy, side * .15, pale, a - 1.047 * 2, 6)
        clover(d, cx, cy, side * .10, ink, a - 1.047 * 2, 6)
    ground = lambda y: [(side * .17, side * y), (side * .3, side * (y - .012)), (side * .5, side * (y + .006)), (side * .7, side * (y - .01)), (side * .84, side * y), (side * .7, side * (y + .035)), (side * .45, side * (y + .04)), (side * .25, side * (y + .03))]
    box = (side * .15, side * .15, side * .70, side * .70)
    if kind == "leaps":
        d.polygon(curve(ground(.775)), fill=pale)
        for q in (.25, .4, .62, .74):
            d.polygon([(side * (q + dx), side * y) for dx, y in ((-.012, .78), (-.03, .69), (0, .77), (.012, .66), (.012, .78), (.035, .71), (.024, .785))], fill=ink)
        put(d, LEAPS, (side * .14, side * .10, side * .72, side * .72), ink, flip)
    elif kind == "sits":
        d.polygon(curve(ground(.80)), fill=pale)
        put(d, SITS, (side * .20, side * .17, side * .62, side * .69), ink, flip)
        d.ellipse([side * (.20 + .62 * ((1 - .695) if flip else .695) - .011), side * (.17 + .69 * .345 - .011), side * (.20 + .62 * ((1 - .695) if flip else .695) + .011), side * (.17 + .69 * .345 + .011)], fill="#ece8da")
    elif kind == "carrot":
        put(d, TOPS, (side * .19, side * .16, side * .66, side * .68), pale, flip)
        put(d, [CARROT], (side * .19, side * .16, side * .66, side * .68), ink, flip)
        for t in (.30, .42, .56, .70):
            x, y = .30 + .50 * t, .22 + .66 * t
            x = 1 - x if flip else x
            d.line([(side * (.19 + .66 * x - .03), side * (.16 + .68 * y + .012)), (side * (.19 + .66 * x + .012), side * (.16 + .68 * y - .008))], fill="#ece8da", width=round(side * .009))
    else:
        d.line([(m, side * .80), (m + side * .02, side * .66), (m, side * .5)], fill=ink, width=round(side * .022))
        clover(d, m, side * .47, side * .235, ink, -math.pi / 2, 3, pale)
    return shade(im.resize((256, 256), Image.LANCZOS), .09, hash(kind) % 99 if False else len(kind))


def moon():
    """What hangs over the fire: a hill, a hare, and the hour of night when neither has anything to do."""
    side = 512 * S // 2
    y, x = np.mgrid[0:side, 0:side] / side
    top, low = np.array([20, 38, 62]), np.array([196, 160, 104])
    k = np.clip((y - .12) / .62, 0, 1)[..., None] ** 1.7
    a = top * (1 - k) + low * k
    far = np.hypot(x - .60, y - .36)
    halo = np.exp(-np.clip(far - .17, 0, 1) * 9)[..., None] * .55
    a = a * (1 - halo) + np.array([246, 226, 176]) * halo
    a[far < .17] = (248, 234, 196)
    im = Image.fromarray(a.astype("uint8"))
    d = ImageDraw.Draw(im)
    for line, c in (((.70, .06, 5, .3), "#5b7462"), ((.76, .05, 4, 2.2), "#35564c"), ((.80, .035, 3, 4.0), "#182e2c")):
        d.polygon([(side * t, side * (line[0] + line[1] * math.sin(t * line[2] + line[3]))) for t in (i / 60 for i in range(61))] + [(side, side), (0, side)], fill=c)
    put(d, SITS, (side * .34, side * .295, side * .50, side * .50), "#14211f")
    r_ = random.Random(4)
    for i in range(120):
        q = r_.uniform(0, 1)
        g = .80 + .035 * math.sin(q * 3 + 4) + r_.uniform(0, .18)
        h = r_.uniform(.02, .055)
        d.polygon([(side * (q - .003), side * g), (side * (q + r_.uniform(-.012, .012)), side * (g - h)), (side * (q + .003), side * g)], fill=r_.choice(("#2c4a3c", "#20382f", "#41604a")))
    for i in range(16):
        q, g = r_.uniform(.04, .96), r_.uniform(.86, .97)
        clover(d, side * q, side * g, side * .014, r_.choice(("#d9a45a", "#e8d9b0", "#c9683c")), r_.random(), 5)
    return shade(im.resize((512, 512), Image.LANCZOS), .10, 5)


def quilt():
    side, n = 512 * 2, 6
    im = Image.new("RGB", (side, side), "#e6dac0")
    d = ImageDraw.Draw(im)
    CLOTH = ("#c9683c", "#2f5d56", "#e2d3b0", "#35567a", "#8aa088", "#b98a45", "#7a3f33")
    c = side / n
    r_ = random.Random(9)
    for i in range(n):
        for j in range(n):
            x, y = i * c, j * c
            a, b = r_.sample(CLOTH, 2)
            if (i + j) % 2:
                d.rectangle([x, y, x + c, y + c], fill="#e6dac0")
                if (i + 2 * j) % 3:
                    clover(d, x + c / 2, y + c * .5, c * .33, a, -math.pi / 2, 3)
                else:
                    put(d, SITS, (x + c * .12, y + c * .06, c * .78, c * .86), b, i % 2 == 0)
            else:
                m = (x + c / 2, y + c / 2)
                q = [(x, y), (x + c, y), (x + c, y + c), (x, y + c)]
                for k in range(4):
                    d.polygon([q[k], q[(k + 1) % 4], m], fill=a if k % 2 else b)
    lit = np.zeros((side, side))
    g = np.arange(side) % c
    seam = np.exp(-np.minimum(g, c - g) / 9)
    lit = 1 - .30 * np.maximum(seam[None, :], seam[:, None])
    im = Image.fromarray((np.asarray(im) * lit[..., None]).astype("uint8"))
    return shade(im.resize((512, 512), Image.LANCZOS), .10, 7)


def frieze():
    """Hares going round, for the edge of things."""
    w, h = 1024 * 2, 256 * 2
    im = Image.new("RGB", (w, h), "#e0d2ae")
    d = ImageDraw.Draw(im)
    for i in range(4):
        put(d, LEAPS, (w / 4 * i + 20, 40, w / 4 - 60, h - 60), ("#2f5046", "#a9552f")[i % 2])
    return shade(im.resize((1024, 256), Image.LANCZOS), .08, 8)


def art():
    im = Image.new("RGB", (1024, 1024))
    im.paste(moon(), (0, 0))
    im.paste(quilt(), (512, 0))
    for i, (k, f) in enumerate((("leaps", False), ("carrot", False), ("sits", True), ("clover", False))):
        im.paste(tile(k, f), (256 * i, 512))
    im.paste(frieze(), (0, 768))
    im.save(OUT / "Textures/burrow_art_x.jpg", quality=92)


def rug():
    """Wool: a green field, a cream border with hares running round it, and clover in the middle."""
    W, H = 1024 * 2, 704 * 2
    im = Image.new("RGB", (W, H), "#a9552f")
    d = ImageDraw.Draw(im)
    b0, b1 = 44, 300
    d.rectangle([b0, b0, W - b0, H - b0], fill="#dccda8")
    d.rectangle([b1 - 26, b1 - 26, W - b1 + 26, H - b1 + 26], fill="#c9683c")
    d.rectangle([b1, b1, W - b1, H - b1], fill="#2d4c43")
    cell, tall = 330, b1 - 26 - b0
    one = Image.new("RGBA", (cell, tall))
    put(ImageDraw.Draw(one), LEAPS, (20, 6, cell - 40, tall - 4), "#2d4c43")
    bite = Image.new("RGBA", (tall, tall))
    q = ImageDraw.Draw(bite)
    put(q, TOPS, (30, 30, tall - 60, tall - 60), "#5f7f58")
    put(q, [CARROT], (30, 30, tall - 60, tall - 60), "#c9683c")
    for k in range(4):  # a side at a time, all going the same way round
        side = im.rotate(90 * k, expand=True)
        w, h = side.size
        n = 4 if w > h else 2
        gap = (w - 2 * (b1 - 26)) / n
        for i in range(n):
            side.paste(one, (round(b1 - 26 + gap * (i + .5) - cell / 2), b0 + 2), one)
        side.paste(bite, (b0, b0), bite)
        im = side.rotate(-90 * k, expand=True)
    d = ImageDraw.Draw(im)
    cx, cy = W / 2, H / 2
    for rad, size, n, c in ((330, 62, 14, "#54755f"), (205, 74, 8, "#c79a52"), (0, 128, 1, "#dccda8")):
        for i in range(n):
            a = 2 * math.pi * i / n
            clover(d, cx + math.cos(a) * rad * 1.5, cy + math.sin(a) * rad * .92, size, c, a + math.pi / 2, 4 if n == 1 else 3)
    a = np.asarray(im.resize((1024, 704), Image.LANCZOS)).astype(float)
    y, x = np.mgrid[0:704, 0:1024]
    knots = 1 + .05 * np.sin(y * math.pi / 3) + .04 * np.sin(x * math.pi / 4 + (y // 6 % 2) * math.pi)
    shade(Image.fromarray(np.clip(a * knots[..., None], 0, 255).astype("uint8")), .14, 3).save(OUT / "Textures/burrow_rug_x.jpg", quality=90)


# -- sounds -----------------------------------------------------------------------------------------------------
def sounds():
    bank = index("bigsoundbank")
    tmp = pathlib.Path(tempfile.mkdtemp())

    def wav(number):
        rec = bank[number]
        f = next(iter(rec["formats"].values()))["file"]
        (tmp / f"{number}.wav").write_bytes(get(f))
        return tmp / f"{number}.wav"

    def cut(number, ours, *filters):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav(number), "-ac", "1", "-ar", "44100", "-af", ",".join(filters), "-c:a", "libvorbis", "-q:a", "4", OUT / "Audio" / f"{ours}.ogg"], check=True)

    def pcm(number):
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", wav(number), "-ac", "1", "-ar", "44100", "-f", "f32le", "-"], check=True, capture_output=True).stdout
        return np.frombuffer(raw, "f4").copy()

    def write(a, ours):
        a = a / max(1e-6, np.abs(a).max()) * .8
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", "44100", "-ac", "1", "-i", "-", "-c:a", "libvorbis", "-q:a", "4", OUT / "Audio" / f"{ours}.ogg"], input=a.astype("f4").tobytes(), check=True)
    # The clock: as many whole swings as fit, so that the join falls between two ticks.
    a = pcm("1567")
    env = np.convolve(np.abs(a), np.ones(441) / 441, "same")[::100]
    e = env - env.mean()
    more = np.correlate(e, e, "full")[len(e) - 1:]
    lo, hi = int(.6 * 441), int(3 * 441)
    swing = (lo + int(np.argmax(more[lo:hi]))) * 100
    first = int(np.argmax(env[:swing // 100])) * 100
    start = max(0, first - swing // 4)
    n = (len(a) - start - 4410) // swing
    n = min(n, 8)
    piece = a[start:start + n * swing].copy()
    fade = 2205
    k = np.linspace(0, 1, fade)
    piece[:fade] = piece[:fade] * k + a[start + n * swing:start + n * swing + fade] * (1 - k)
    write(piece, "loop_tick")
    print(f"clock: {n} swings of {swing / 44100:.3f} s")
    # A pan coming to the boil, its end laid over its beginning.
    a = pcm("0149")
    a = a[int(1.5 * 44100):int(11.5 * 44100)]
    fade = 44100
    k = np.sqrt(np.linspace(0, 1, fade))
    b = a[:-fade].copy()
    b[:fade] = b[:fade] * k + a[-fade:] * k[::-1]
    write(b, "loop_simmer")
    # The first stops half a second after it starts, as the drawers do. Of the second only the end: it is heard once a drawer is in.
    cut("1499", "drawer_open", "loudnorm=I=-20", "atrim=start=0.24", "asetpts=PTS-STARTPTS", "afade=t=in:d=0.02")
    cut("1500", "drawer_shut", "loudnorm=I=-20", "atrim=start=0.915", "asetpts=PTS-STARTPTS", "afade=t=in:d=0.01")
    # The first bite's worth of somebody cutting a carrot.
    a = pcm("1598")
    env = np.convolve(np.abs(a), np.ones(882) / 882, "same")
    hit = int(np.argmax(env > env.max() * .35))
    p = a[max(0, hit - 1500):hit + 16000].copy()
    p[-6000:] *= np.linspace(1, 0, 6000)
    write(p, "crunch")


if __name__ == "__main__":
    for d in ("Textures", "Audio"):
        (OUT / d).mkdir(parents=True, exist_ok=True)
    textures()
    art()
    rug()
    sounds()
