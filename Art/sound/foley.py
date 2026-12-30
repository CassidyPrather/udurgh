"""Sounds cut from recordings, and some mixed from several: BigSoundBank's (bigsoundbank.com), and others' from the Internet
Archive and Wikimedia Commons. All are CC0. Writes Assets/Udurgh/Shared/Audio/*.ogg, and what one room alone uses (HOME) to
its own Audio folder.

    uv run --with numpy --with scipy --with soundfile --with pyloudnorm Art/sound/foley.py [names]      (needs ffmpeg on the PATH)

The recordings come from the mirror at cc0.cor.home, which only answers on Cor's network (UDURGH_CC0 names another), and
are kept in Art/.cache. None of them is in the repository. A new recording needs its number in CREDITS.md. Do not fetch from
bigsoundbank.com itself: its robots.txt and ai.txt ask scripts not to. What the mirror lacks comes from ELSEWHERE.
"""
import json, math, os, pathlib, subprocess, sys, urllib.parse, urllib.request
import numpy as np, soundfile as sf, pyloudnorm
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import butter, fftconvolve, resample_poly, sosfiltfilt

REPO = pathlib.Path(__file__).resolve().parents[2]
OUT = REPO / "Assets/Udurgh/Shared/Audio"
CACHE = REPO / "Art/.cache"
LIBRARY = os.environ.get("UDURGH_CC0", "http://cc0.cor.home")
RATE = 48000
have = {}

# How loud each is: (peak in dBFS, loudest 0.4 s in LUFS), or for a loop (peak, LUFS over the whole). Most are
# those of the sounds that were here before, so that no room had to change its volumes.
LEVEL = {
    "glass_0": (-1.1, -27.3), "glass_1": (-.9, -28.0), "glass_2": (-.9, -22.5), "glass_smash": (-3, -18.7), "china_smash": (-2.9, -19.6), "ice_sets": (-2.9, -17.3),
    "wood_smash": (-2.9, -19.3), "bulb_pop": (-3.1, -23.1), "bolt_draws": (-3.2, -21.1), "bolt_shoots": (-2.4, -20), "plate_0": (-1, -24.7), "plate_1": (-.9, -24.4),
    "tink_0": (-6, -19.7), "tink_1": (-6.1, -19.7), "tink_2": (-6.7, -19.1), "metal_0": (-1, -18.9), "metal_1": (-1.4, -20.5), "metal_2": (-1.1, -26.8),
    "wood_0": (-1.2, -22.3), "wood_1": (-1, -19.8), "creak_0": (-9.1, -22.5), "creak_1": (-7.8, -22.2), "door_open": (-.5, -17.1), "door_close": (-2.7, -17),
    "cloth_1": (-8, -27), "cloth_2": (-7, -27), "cloth_3": (-7, -26.5), "cloth_4": (-8, -28), "wood_2": (-1.2, -21.5), "wood_3": (-1.5, -21.5), "tink_3": (-6.2, -20), "tink_4": (-6.4, -19.8), "metal_3": (-1.2, -21),
    "rustle_0": (-8, -24.3), "rustle_1": (-7.8, -23.6), "rustle_2": (-8, -24), "rustle_3": (-8, -24), "ignite": (-4.3, -17.3), "hiss": (-7.6, -20.2), "drip_0": (-6.2, -24.1), "drip_1": (-6.3, -23.6), "drip_2": (-6.1, -23.3),
    "splash_0": (-3.9, -20.1), "splash_1": (-3.7, -19), "splash_2": (-4.1, -18.5), "bite": (-4.2, -24.4), "click": (-.9, -29.5), "ding": (-4.2, -14.7),
    "loop_fire": (-3.6, -30.1), "loop_rain": (-4.9, -16.4), "loop_pour": (-6.1, -22.7), "loop_night": (-9.4, -22.8),
    "loop_fry": (-6, -24), "loop_simmer": (-6, -25), "sizzle_0": (-5, -20.5), "sizzle_1": (-5, -20.5), "pop_toast": (-2, -27), "knife_chop_0": (-2, -28), "knife_chop_1": (-2, -28),
    "lid_0": (-3, -23), "drawer_0": (-3, -21), "page_0": (-6, -25), "thud_0": (-3, -21), "thud_1": (-3, -21),
    "pane_smash": (-2, -17.5), "glass_crash": (-2.5, -20), "wall_heavy": (-2, -17), "wall_light": (-3, -21), "splash_3": (-3.9, -20), "plunge_0": (-3, -17.5), "plunge_1": (-3, -17.5),
    "china_0": (-3.5, -24.5), "china_1": (-7, -24.5), "mug_0": (-5, -25),
    "firework_rise_0": (-8, -19), "firework_rise_1": (-13, -20), "firework_burst_0": (-1.5, -14), "firework_burst_1": (-1.5, -14), "firework_burst_2": (-1.5, -14), "firework_burst_3": (-1.5, -17),
    "firework_crackle_0": (-3, -19), "firework_crackle_1": (-3, -19),
    "toy_0": (-5, -17.5), "toy_1": (-5, -17.5), "toy_2": (-5, -17.5), "duck_0": (-4, -17.5), "duck_1": (-4, -17.5), "rubber_0": (-5, -18.5), "rubber_1": (-5, -18.5), "sand_0": (-6, -18), "sand_1": (-6, -18),
    "rub_0": (-6, -20), "rub_1": (-6, -20), "chalk_0": (-5, -24), "chalk_1": (-5, -24), "tap_turns": (-6, -20), "cockatoo_0": (-5, -18), "cockatoo_1": (-5, -18), "rosella_0": (-6, -19), "rosella_1": (-6, -19),
    "peep_0": (-7, -19), "peep_1": (-7, -19), "horn": (-3.7, -10), "ship_bell": (-3, -16), "bell_0": (-6, -22), "bell_1": (-7, -23), "ball_0": (-3, -21), "ball_1": (-3, -21), "bike_bell_0": (-5, -21), "bike_bell_1": (-5, -21), "wicker_0": (-7, -26), "wicker_1": (-7, -26), "cabinet_0": (-3, -21), "cabinet_1": (-3, -21), "zip_0": (-6, -23),
    "boot_0": (-4, -24), "boot_1": (-4, -24), "chain_0": (-6, -24), "chain_1": (-6, -24), "stone_0": (-3, -24), "stone_1": (-3, -24), "stone_2": (-3, -24), "bag_0": (-4, -23), "bag_1": (-4, -23), "clock_strikes": (-4, -18), "gong_0": (-4, -17), "spark": (-4, -20.3), "engine_rev": (-2.9, -13), "loop_wind": (-6, -22.6), "loop_draught": (-7, -23.5), "loop_sea": (-5.8, -24.9), "loop_leaves": (-7.9, -24.3),
    "loop_hum": (-9, -20), "loop_neon": (-10, -23.2),
    "loop_harbour": (-5, -24), "loop_projector": (-8, -23), "loop_diningroom": (-7, -26), "loop_boughs": (-6, -23), "loop_bush": (-7, -24), "loop_shore": (-6, -23),
    "loop_grass": (-7, -24), "loop_moon": (-7, -23), "loop_pools": (-5, -24), "loop_flat": (-8, -25),
    "loop_arena": (-8, -26), "loop_evening": (-7, -25),
    "float_0": (-4, -23), "float_1": (-4, -24), "hollow_0": (-4, -23), "hollow_1": (-4, -23),
    "gun_0": (-3, -15), "shutter_runs": (-6, -22), "steel_shut": (-3, -19), "can_drop": (-5, -22), "loop_fan": (-9, -25),
}
# Whose it is, when only one room uses it.
HOME = {"loop_harbour": "TheKeelhouse", "loop_projector": "PictureHouse", "loop_diningroom": "AccordDinner", "loop_boughs": "CorsNest", "loop_bush": "BigWalk", "loop_shore": "BigWalk",
        "loop_grass": "PinkHillZone", "loop_moon": "CerisMoon", "loop_pools": "AlienBloom", "loop_flat": "CatTower", "loop_arena": "TopArena", "gun_0": "Bunker", "shutter_runs": "Bunker", "steel_shut": "Bunker",
        "can_drop": "Bunker", "loop_fan": "Bunker"}
# Made with OpenAI's tools by Pixel, who gave them: files kept in Art/.cache/pixel, which are not in the repository.
PIXEL = {"pane": "Glass-Pane.mp3", "small": "Glass-Small.mp3", "heavy": "Wall-Heavy.mp3", "light": "Wall-Light.mp3", "deep": "Water-Deep.mp3", "shallow": "Water-Shallow.mp3",
         "b1519": "1519.flac"}         # and one of BigSoundBank's that the mirror has not got
# From archive.org: the item, and the file in it. From Wikimedia Commons: its name there. fetch() looks at the licence again.
JUDY = "_Nicholas Judy_TDC.wav"
ELSEWHERE = {
    "show": ("Designers-Choice-Collection-Fireworks", "FIREWORKS/COMMERCIAL/FRWKComr-Samsung Galaxy Smartphone, CU_Fireworks, Whistling, Crackling, Exploding" + JUDY),
    "crackle": ("Designers-Choice-Collection-Fireworks", "FIREWORKS/RECREATIONAL/FRWKRec-Samsung Galaxy Smartphone, CU_Fireworks, Crackling, Sizzling, Long Sequence" + JUDY),
    "launch": ("SSE_Library_FIREWORKS", "COMMERCIAL/FRWKComr_Fireworks rocket launching_CS_USC.wav"),
    "whiz": ("SSE_Library_FIREWORKS", "COMMERCIAL/FRWKComr_Many fireworks rockets whiz by_CS_USC.wav"),
    "marina": ("PortEsportiuDeLlan", "Port esportiu de Llançà.wav"),
    "ship": ("GOLD_TAPE_27_Creaks", "G27-11-Ship Creaks.wav"),
    "timber": ("GOLD_TAPE_27_Creaks", "G27-12-Quiet Wooden Creak.wav"),
    "super8": ("Designers-Choice-Collection-Communications", "COMMUNICATIONS/AUDIO VISUAL/COMAv-Blue Snowball Microphone, CU_Projector, Film, 8mm, Super 8, Reverse Switch, On, Run, Off" + JUDY),
    "longcase": ("Designers-Choice-Collection-Clocks", "CLOCKS/TICK/CLOCKTick-Samsung Galaxy Smartphone, CU_Grandfather Clock, Looped" + JUDY),
    "wood": ("VentAlValleDelOllo", "Vent al Valle del Ollo.wav"),
    "cicadas": ("summertime-cicadas-texas-nature-sounds", "Cicadas.mp3"),
    "ribadeo": ("ribadeo-playa", "Ribadeo Playa.wav"),
    "chimes": ("Designers-Choice-Collection-Musical", "MUSICAL/CHIME/MUSCChim-Tascam DR05, CU_Wind Chimes, Large, Pentatonic, Ringing" + JUDY),
    "koshi": ("commons", "Windglockenspiel.Koshi.ogg"),
    "cave": ("commons", "Smodinkna pečina, vodne kapljice.flac"),
}
# How far a tail may be brought up. Only for recordings with nothing behind the sound.
SOFT = {"tink_0": .5, "tink_1": .5, "tink_2": .5, "wood_0": .4, "wood_1": .4, "ding": .3, "drip_0": .1, "drip_1": .1, "drip_2": .1, "hiss": .1, "sizzle_0": 0, "sizzle_1": 0,
        **{f"firework_{n}": 0 for n in ("rise_0", "rise_1", "burst_0", "burst_1", "burst_2", "burst_3", "crackle_0", "crackle_1")}}


def asked(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "cc0-sound-fetch/1.0"}), timeout=90)


def elsewhere(item, name):
    out = CACHE / ("commons" if item == "commons" else f"archive.org/{item}") / name.rsplit("/", 1)[-1]
    if out.exists():
        return out
    if item == "commons":
        query = dict(action="query", format="json", titles="File:" + name, prop="imageinfo", iiprop="url|extmetadata")
        info = next(iter(json.load(asked("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(query)))["query"]["pages"].values()))["imageinfo"][0]
        url, licence = info["url"], info["extmetadata"]["LicenseUrl"]["value"]
    else:
        url, licence = f"https://archive.org/download/{item}/{urllib.parse.quote(name)}", json.load(asked("https://archive.org/metadata/" + item))["metadata"]["licenseurl"]
    assert "publicdomain/zero" in licence, (item, licence)
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_suffix(".part")
    with asked(url) as r, open(part, "wb") as f:
        while piece := r.read(1 << 20):
            f.write(piece)
    part.replace(out)
    return out


def fetch(source):
    """The recording with BigSoundBank's number, b0726 for 726, or one of ELSEWHERE."""
    if source in ELSEWHERE:
        return elsewhere(*ELSEWHERE[source])
    if source in PIXEL:
        return CACHE / "pixel" / PIXEL[source]
    index = CACHE / "bigsoundbank.json"
    if not index.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(f"{LIBRARY}/index/by-pack/bigsoundbank.json", index)
    record = next(r for r in json.loads(index.read_text(encoding="utf-8"))["items"] if r["id"] == "bigsoundbank/" + source[1:])
    assert record["license"].startswith("CC0"), record
    rel = record["formats"]["wav"]["file"]
    out = CACHE / rel
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        part = out.with_suffix(".part")
        urllib.request.urlretrieve(f"{LIBRARY}/{urllib.parse.quote(rel)}", part)
        part.replace(out)
    return out


def cut(source, start=0, length=None, pitch=1.0, low=40, high=None, side=None):
    """Mono, at our rate. pitch: as a tape played faster. side: one microphone of two, where both together cancel out."""
    if (source, side) not in have:
        x, r = sf.read(fetch(source), always_2d=True)
        x = x.mean(1) if side is None else x[:, side]
        g = math.gcd(r, RATE)
        have[source, side] = resample_poly(x, RATE // g, r // g) if r != RATE else x
    x = have[source, side][int(start * RATE):None if length is None else int((start + length) * RATE)]
    if pitch != 1:
        x = resample_poly(x, 200, round(200 * pitch))
    x = sosfiltfilt(butter(2, low, "high", fs=RATE, output="sos"), x)
    return sosfiltfilt(butter(2, high, "low", fs=RATE, output="sos"), x) if high else x


def one(x):
    return x / (np.abs(x).max() + 1e-12)


def ends(x, up=.001, down=.02):
    x = x.copy()
    a, b = max(2, int(up * RATE)), max(2, int(down * RATE))
    x[:a] *= np.linspace(0, 1, a)
    x[-b:] *= .5 + .5 * np.cos(np.linspace(0, np.pi, b))
    return x


def dying(x, tau, after=0.0):
    t = np.maximum(0, np.arange(len(x)) / RATE - after)
    return x * np.exp(-t / tau)


def mix(seconds, *layers):
    """layers: (sound, seconds late, loudness)."""
    out = np.zeros(int(seconds * RATE))
    for x, late, loud in layers:
        at = int(late * RATE)
        n = min(len(x), len(out) - at)
        if n > 0:
            out[at:at + n] += x[:n] * loud
    return out


def level(x, ms=1.0, hold=3.0):
    e = maximum_filter1d(np.abs(x), int(hold * RATE / 1000) | 1)
    return uniform_filter1d(e, int(ms * RATE / 1000) | 1) + 1e-9


def hits(source, a, b, most=99, longest=.28, **how):
    """Every separate knock between two times in a recording, each up to the next."""
    x = cut(source, a, b - a, **how)
    n = int(.002 * RATE)
    e = 20 * np.log10(np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-9)
    on = [i for i in range(10, len(e) - 5) if e[i:i + 3].max() > e.max() - 26 and e[i + 1] - np.median(e[i - 9:i - 1]) > 14 and e[i + 1] > e[i - 1] + 8]
    on = [i for k, i in enumerate(on) if k == 0 or i - on[k - 1] > 6]
    out = []
    for k, i in enumerate(on):
        end = min(i + int(longest / .002), on[k + 1] - 1 if k + 1 < len(on) else len(e))
        if end - i > 14:
            out.append(ends(one(x[max(0, i - 1) * n:end * n]), .0005, .012))
    return out[:most]


def loud(x):
    m = pyloudnorm.Meter(RATE)
    y = np.concatenate([np.zeros(int(.4 * RATE)), x, np.zeros(int(.4 * RATE))])
    for f in m._filters.values():
        y = f.apply_filter(y)
    c, n = np.cumsum(y * y), int(.4 * RATE)
    return -.691 + 10 * np.log10(((c[n:] - c[:-n]) / n).max() + 1e-12)


def whole(x):
    return pyloudnorm.Meter(RATE).integrated_loudness(np.concatenate([x, x]) if len(x) < 6 * RATE else x)


def limit(x, top, edge="constant"):
    """Turned down for as long as it is over, a little before and a little after."""
    n = int(.0015 * RATE) | 1
    g = np.minimum(1, top / (maximum_filter1d(np.abs(x), 2 * n + 1, mode=edge) + 1e-12))
    e = edge if edge == "wrap" else "nearest"
    return x * uniform_filter1d(uniform_filter1d(g, n, mode=e), n, mode=e)


def search(f, lo, hi, high):
    """Where f, which rises from lo to hi, first gets as high."""
    if f(hi) < high:
        return hi
    for _ in range(16):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if f(mid) >= high else (mid, hi)
    return hi


def fit(name, x, is_loop=False):
    """As loud as LEVEL says and as high at its peak, or nearly: a peak too high for that has its tail brought up a little
    and is then limited, one too low is sharpened against its tail. The loudness is what is kept if both cannot be."""
    peak, want = LEVEL[name]
    measure, edge = (whole, "wrap") if is_loop else (loud, "constant")
    crest = lambda y: 20 * np.log10(np.abs(y).max()) - measure(y)
    x = one(x)
    was, note = crest(x), []
    if not is_loop:
        e = level(x, 4, 8)
        e = np.maximum(e / e.max(), .003)
        bend = lambda k: x * e ** k
        if was > peak - want:
            k = -search(lambda k: -crest(bend(-k)), 0, SOFT.get(name, .3), want - peak)
        else:
            k = search(lambda k: crest(bend(k)), 0, .45, peak - want)
        x = one(bend(k))
        note.append(f"bent {k:+.2f}")
    if crest(x) > peak - want + .1:
        d = search(lambda d: -crest(limit(x, 10 ** (-d / 20), edge)), 0, 14 if is_loop else 7, want - peak)
        x = limit(x, 10 ** (-d / 20), edge)
        note.append(f"limited {d:.1f} dB")
    y = x * 10 ** ((want - measure(x)) / 20)
    top = 10 ** (-.8 / 20)
    if np.abs(y).max() > top:
        note.append(f"limited {20 * math.log10(np.abs(y).max() / top):.1f} dB more")
        y = limit(y, top, edge)
    return y, f"crest {was:.0f}, wanted {peak - want:.0f}; " + ", ".join(note)


def calm(x):
    """A loop may begin anywhere: this one where it is quietest."""
    e = uniform_filter1d(x * x, int(.03 * RATE), mode="wrap")
    return np.roll(x, -int(np.argmin(e)))


def start(x, under=-40):
    """From its first sample of sound."""
    i = int(np.argmax(np.abs(x) > np.abs(x).max() * 10 ** (under / 20)))
    return x[max(0, i - 24):]


def loop(x, seconds, fade=.5):
    """Folds the tail over the head, so it can go round for ever."""
    n, f = int(RATE * seconds), int(RATE * fade)
    assert len(x) >= n + f, (len(x) / RATE, seconds + fade)
    ramp = np.linspace(0, 1, f)
    out = x[:n].copy()
    out[:f] = x[:f] * np.sqrt(ramp) + x[n:n + f] * np.sqrt(1 - ramp)
    return out


def even(x, seconds=1.5, much=1.0):
    """Takes the slow rise and fall out of a bed, or some of it."""
    n = int(seconds * RATE)
    e = np.sqrt(uniform_filter1d(x * x, n, mode="nearest")) + 1e-9
    return x * (np.median(e) / e) ** much


def echo(x, seconds, tail, high, seed=1):
    """The sound of a big place after x: what is left of it, darker, dying away for tail seconds. Only the echo."""
    n = int(tail * 1.6 * RATE)
    r = np.random.default_rng(seed).standard_normal(n) * 10 ** (-3 * np.arange(n) / RATE / tail)
    r = sosfiltfilt(butter(1, high, "low", fs=RATE, output="sos"), r)
    y = fftconvolve(x, r / np.sqrt((r * r).sum()))[:int(seconds * RATE)]
    return np.pad(y, (0, int(seconds * RATE) - len(y)))


def scatter(rng, pieces, many, spread, seconds, pitch, die, first=0.0):
    """many bits of pieces, thick at first and thinner after, smaller and quieter as they go."""
    out = np.zeros(int(seconds * RATE))
    for _ in range(many):
        at = first + rng.exponential(spread)
        if at > seconds - .05:
            continue
        p = pieces[rng.integers(len(pieces))]
        up = rng.uniform(*pitch) * (1 + .35 * at / seconds)
        p = resample_poly(p, 100, round(100 * up))
        i = int(at * RATE)
        n = min(len(p), len(out) - i)
        out[i:i + n] += p[:n] * math.exp(-at / die) * 10 ** (rng.normal(-6, 5) / 20)
    return out


def glass_smash():
    rng = np.random.default_rng(1)
    clinks = hits("b1201", 0, 4.6) + hits("b1205", 0, 39)
    grit = dying(one(cut("b0201", 10.4, 1.2, low=2500)), .30)
    crack = one(cut("b0050", 1.15, .22, low=300))
    x = mix(1.25, (one(cut("b1204", 32.73, .4)), 0, .55), (crack, .004, .8), (one(cut("b1301", 7.13, .12)), 0, .5), (scatter(rng, clinks, 14, .012, 1.25, (.75, 1.3), .5), .002, .55),
            (scatter(rng, clinks, 130, .30, 1.25, (1.0, 2.1), .55), .02, .40), (grit, .015, .16))
    return ends(x, .0005, .25)


def china_smash():
    rng = np.random.default_rng(4)
    plates = hits("b1190", 0, 24) + hits("b1189", 0, 35) + hits("b1183", 0, 9.9)
    clinks = hits("b1194", 0, 19)
    x = mix(1.0, (one(cut("b1189", 34.6, .3)), 0, .8), (one(cut("b1200", 16.78, .3)), .004, .7), (one(cut("b0536", .13, .15, .8)), 0, .4), (scatter(rng, plates, 10, .012, 1, (.8, 1.2), .5), .003, .5),
            (scatter(rng, plates, 42, .17, 1, (1.1, 1.9), .33), .02, .55), (scatter(rng, clinks, 10, .2, 1, (.9, 1.3), .35), .06, .16), (dying(one(cut("b0201", 5.4, .9, .7, low=1200)), .22), .02, .10))
    return ends(x, .0005, .2)


def wood_smash():
    rng = np.random.default_rng(3)
    twigs = hits("b1301", 0, 15.5, longest=.12, pitch=.6) + hits("b1301", 0, 15.5, longest=.1, pitch=.8)
    x = mix(.85, (one(cut("b0536", .13, .16, .75)), 0, 1), (one(cut("b1301", 7.10, .16, .55)), .008, .7), (one(cut("b1301", 13.73, .16, .7)), .045, .6), (one(cut("b0516", 4.30, .5)), .09, .55),
            (scatter(rng, twigs, 34, .13, .85, (.7, 1.3), .3), .01, .5))
    return ends(x, .0005, .15)


def ice_sets():
    """Small cracks that run together, and then the one that goes right across."""
    rng = np.random.default_rng(8)
    ticks = hits("b1301", 0, 15.5, longest=.07, low=900) + hits("b0050", 0, 7.6, longest=.08, low=900)
    rings = hits("b1205", 0, 39, longest=.25)
    x = np.zeros(int(1.9 * RATE))
    for k in range(80):
        at = 1.15 * (1 - rng.uniform(0, 1) ** 1.9)
        kind = ticks if rng.uniform() < .72 else rings
        p = resample_poly(kind[rng.integers(len(kind))], 100, round(100 * (rng.uniform(.8, 1.5) if kind is ticks else rng.uniform(.42, .8))))
        i = int(at * RATE)
        n = min(len(p), len(x) - i)
        x[i:i + n] += p[:n] * (.12 + .55 * (at / 1.15) ** 2) * 10 ** (rng.normal(-4, 4) / 20)
    last = mix(.7, (one(cut("b1301", 7.10, .16, .62)), 0, .8), (one(cut("b1205", .30, .3, .45)), .004, .8), (one(cut("b1204", 36.15, .2, .6)), .002, .5))
    return ends(mix(1.9, (x, 0, 1), (last, 1.2, 1)), .001, .3)


def bulb_pop():
    rng = np.random.default_rng(5)
    clinks = hits("b1201", 0, 4.6)
    return ends(mix(.42, (dying(one(cut("b0116", .10, .08, .7)), .018), 0, .8), (one(cut("b1301", 7.13, .05, .8)), 0, 1), (scatter(rng, clinks, 26, .10, .42, (1.1, 1.9), .2), .006, .6)), .0005, .1)


def plain(source, at, length, down=.05, tau=None, after=0.0, **how):
    x = start(cut(source, at, length, **how))
    return ends(dying(x, tau, after) if tau else x, .0008, down)


def rustle(at, length, crinkle):
    return ends(mix(length, (one(cut("b1254", at, length, low=250)), 0, 1), (one(cut("b1222", crinkle, length, low=800)), 0, .30)), .012, .16)


def ignite():
    """A curtain shaken near the microphone, low, and the first of the crackle."""
    whoomph = one(cut("b0399", 10.28, .40, .62, low=50, high=2600))
    air = dying(one(cut("b0399", 4.35, .75, .8, low=120, high=5000)), .22)
    return ends(mix(.75, (ends(whoomph, .03, .3), 0, 1), (ends(air, .05, .2), .02, 1.0), (one(cut("b0987", .3, .7, low=1200)), .06, .4)), .01, .2)


def sizzle(source, at, tau, pan):
    """What lands, and then the fat."""
    fat = one(cut("b0314", 15 + at / 4, 1.5, low=250)) + .4 * one(cut(source, at, 1.5, low=350, high=11000))
    n = np.arange(len(fat)) / RATE
    return ends(mix(1.5, (fat * np.minimum(1, n / .035) * (.18 + .82 * np.exp(-n / tau)), .012, 1), (dying(one(cut("b0726", pan, .3, 1.15)), .05), 0, .35)), .0008, .5)


def simmer():
    broth, small = even(cut("b0491", 0, None, low=70)), even(cut("b0492", .1, None, low=70))
    a = loop(broth, 5.4, .9)
    b = loop(small, 10.8, 1.2)
    return np.concatenate([a, a]) / np.std(a) + .55 * b / np.std(b)


def rain():
    """Three stretches of the same shower at once: no drop stands out, so nobody hears it come round."""
    x = sum(one(even(cut("b1019", at, 26.2, low=90))) / k for at, k in ((3, 1), (31, 1.1), (60, 1.2)))
    return loop(x, 24, 2)



def burst(at, length, after, seconds=3.4, source="show", seed=1, **how):
    """One shell of a real show, faded before the next, and what comes back from the houses, which the telephone was too near to hear."""
    x = one(ends(dying(start(cut(source, at, length, **how), -24), .55, after), .0008, .35))
    far = sosfiltfilt(butter(1, 900, "low", fs=RATE, output="sos"), x)
    back = mix(seconds, (far, .31, .20), (far, .74, .11), (far, 1.32, .06))
    return ends(mix(seconds, (x, 0, 1), (back, 0, 1), (echo(x, seconds, 2.6, 700, seed), .03, .5)), .0005, .9)


def crackle(at, length, tau, seed):
    x = one(cut("crackle", at, length, low=250, high=9000))
    return ends(mix(length + .7, (dying(ends(x, .02, .4), tau, length * .45), 0, 1), (echo(x, length + .7, 1.2, 2500, seed), .02, .12)), .004, .5)


def bed(x):
    return x / np.std(x)


def harbour():
    """Boats at their ropes in a small marina, one microphone of the two, and under it a wooden ship's timbers."""
    s = 37
    x = cut("marina", 101, s, low=90, side=0)
    x = bed(limit(x, 7 * np.median(np.abs(x)) / .6745))
    for source, at, long, late, loud in (("ship", 18.7, 3.2, 4.5, .9), ("ship", 43.05, 1.25, 12.0, .7), ("ship", 48.4, 4.0, 19.5, .8), ("timber", 34.4, 2.0, 28.5, .55)):
        c = ends(cut(source, at, long, low=110, high=3200), .2, .4)
        c = bed(c)
        x += mix(s, (c, late, loud * .5), (echo(c, long + 1, .8, 1200), late, .2 * loud))
    return loop(x, s - 2, 2)


def diningroom():
    """A longcase clock beats seconds: the two knocks of a real one, set that far apart, in a big room with nobody in it."""
    s, n = 32, RATE
    x = np.zeros(s * n)
    knocks = [.8 * one(cut("longcase", 0, .32, low=90)), one(cut("longcase", .815, .28, low=90))]
    for i in range(s):
        k = ends(knocks[i % 2], .0008, .08)
        at = i * n + (900 if i % 2 else 200)
        x[at:at + len(k)] += k
    wet = echo(np.concatenate([x, x]), 2 * s, 1.5, 1800)[s * n:]
    air = loop(cut("b2387", 108, s + 3, low=60, high=500), s, 3)
    return x * .8 + wet * .55 + .010 * bed(air)


def boughs():
    """Wind heard from inside a wood, and big timber giving way to it, slowed down."""
    s = 38
    x = bed(even(cut("wood", 2, s, low=70), 4, .5))
    for source, at, long, late, loud in (("ship", 30.2, 4.4, 5.5, .9), ("ship", 18.7, 3.1, 14.5, .6), ("ship", 23.1, 2.0, 22.5, .7), ("ship", 48.4, 3.8, 28.0, .8)):
        c = bed(ends(cut(source, at, long, .72, low=90, high=2200), .4, .9))
        x += mix(s, (c, late, loud * .42), (echo(c, len(c) / RATE + 1, 1.0, 1200), late, .2 * loud))
    return loop(x, s - 3, 3)


def bush():
    """Cicadas on a hot day, and a little dry wind."""
    s = 45
    x = bed(cut("cicadas", 9, s, low=1500, high=11000)) + .55 * bed(cut("wood", 36, s, low=250, high=3000))
    return loop(x, s - 3, 3)


def grass():
    """The lightest of the wind in that wood without its low end, which is what grass has, and glass chimes some way off."""
    s = 39
    x = bed(even(cut("wood", 82, s, low=500, high=6000), 4, .5))
    for at, long, late, loud in ((24.15, 9, 5, .34), (40.05, 8, 23, .26)):
        k = bed(ends(cut("koshi", at, long, low=250, high=3800), .02, 3))
        x += mix(s, (k, late, .4 * loud), (echo(k, long + 3, 2.4, 2500), late, loud))
    return loop(x, s - 3, 3)


def moon():
    """Big wind chimes at two fifths of their speed, from further off than they were, over next to no air."""
    s = 38
    k = bed(even(cut("chimes", 22, s * .4 + .2, .4, low=90, high=1500), 5))[:s * RATE]
    x = .45 * k + echo(k, s, 4.5, 900)
    return loop(x + .22 * bed(cut("wood", 50, s, low=120, high=700)), s - 4, 4)


def pools():
    """Drops in a cave at half speed: larger drops, in a larger place."""
    s = 38
    k = bed(cut("cave", 79.3, s / 2 + .1, .5, low=170, high=6000))[:s * RATE]
    return loop(k + .8 * echo(k, s, 2.6, 1500), s - 3, 3)


def drone(x, seconds, fade=.4):
    """A loop of something that hums. The end is laid over the beginning where both waves run alike, so nothing dips there."""
    f, n = int(fade * RATE), int(seconds * RATE)
    head = x[:f]
    n += int(np.argmax([np.dot(head, x[n + k:n + k + f]) for k in range(RATE // 40)]))
    ramp = np.linspace(0, 1, f)
    return np.concatenate([head * ramp + x[n:n + f] * (1 - ramp), x[f:n]])


def flat():
    """A flat with its window to, and one car a street away."""
    s = 34
    x = bed(cut("b2388", 151, s, low=70, high=1500))
    car = ends(cut("b2387", 81.5, 13, low=60, high=600), 3, 3.5)
    return loop(x + mix(s, (bed(car), 12, .42)), s - 3, 3)


def arena():
    """Under a plastic lid, on the floor of somebody's bedroom: their clock, as large as a house, and the house's own breath."""
    tick = drone(cut("b2655", 31, 27.5, low=120, high=1500), 26, .03)
    n = len(tick)
    dome = echo(np.concatenate([tick, tick]), 2 * n / RATE, .9, 700)[n:2 * n]
    air = loop(cut("b0174", 1.5, 32, low=45, high=320), n / RATE, 3)
    m = min(len(air), len(dome), n)
    return .30 * bed(tick[:m]) + .55 * bed(dome[:m]) + .42 * bed(air[:m])


def gun():
    """A tank's, heard from its own roof: the crack, the weight of it, and the garage giving it back."""
    crack, far = one(cut("b1807", 0, .2, pitch=.42)), one(cut("b1023", 0, 3.2, pitch=.78, low=28))
    dry = mix(2.8, (crack, 0, .9), (far, 0, 1.0))
    return ends(dry + .5 * one(echo(dry, 2.8, 1.5, 900)), .0005, .9)


def float_of(ball, at, pitch):
    """The tap of a glass ball, and the air and the glass of something larger ringing after it."""
    return ends(mix(.6, (one(cut(ball, at, .05, pitch=pitch)), 0, .5), (dying(one(start(cut("b1201", 2.33, .3, pitch=pitch))), .13), .001, 1)), .0008, .2)


ONES = {
    # A net float: a glass ball, taken down to the size of a head.
    "float_0": lambda: float_of("b2240", .055, .62), "float_1": lambda: float_of("b2241", .295, .70),
    "hollow_0": lambda: plain("b0628", .178, .28, .1, pitch=.8), "hollow_1": lambda: plain("b0628", 1.008, .27, .1, pitch=.7),
    "gun_0": gun, "shutter_runs": lambda: ends(cut("b1498", 6.1, 5.2, low=60), .12, .5),
    "steel_shut": lambda: ends(mix(1.6, (one(cut("b2358", 1.84, 1.0, pitch=.62, low=35)), 0, 1), (one(cut("b2360", .22, .8, pitch=.5, low=35)), .015, .7)), .001, .7),
    "can_drop": lambda: ends(mix(2.0, (one(cut("b2360", .24, .22, pitch=.8)), 0, .55), (one(cut("b0246", 0, 1.5)), .30, .9)), .001, .3),
    "glass_0": lambda: plain("b1204", 16.27, .26), "glass_1": lambda: plain("b1205", 30.33, .34, .1), "glass_2": lambda: ends(mix(.3, (one(cut("b1301", 2.17, .1)), 0, .8),
        (plain("b1201", 2.33, .3), .001, .9), (plain("b0050", 6.85, .12), 0, .6)), .0005, .08),
    "glass_smash": glass_smash, "china_smash": china_smash, "wood_smash": wood_smash, "ice_sets": ice_sets, "bulb_pop": bulb_pop,
    "plate_0": lambda: plain("b0726", 315.33, .5, .12, .12, .03), "plate_1": lambda: plain("b0726", 22.33, .5, .12, .12, .03),
    "tink_0": lambda: plain("b1205", .29, .33, .1), "tink_1": lambda: plain("b0411", 39.42, .30, .15, pitch=.62), "tink_2": lambda: plain("b0411", 25.40, .33, .15, pitch=.74),
    "metal_0": lambda: plain("b0405", 3.8, .5, .2, .10, .02, pitch=.75), "metal_1": lambda: plain("b0406", 9.68, .45, .2, .08, .02, pitch=.72), "metal_2": lambda: plain("b0403", 4.05, .5, .2, .08, .02, pitch=.68),
    "wood_0": lambda: plain("b0095", 9.52, .4, .1), "wood_1": lambda: plain("b0666", 5.71, .4, .1),
    "cloth_1": lambda: ends(cut("b0399", 12.95, .52, low=90, high=7000), .03, .2), "cloth_2": lambda: ends(cut("b0399", 9.74, .72, low=90, high=7000), .05, .3),
    "cloth_3": lambda: ends(cut("b0399", 11.37, .50, low=90, high=7000), .03, .2), "cloth_4": lambda: ends(cut("b0013", 2.16, .48, .8, low=120, high=7500), .03, .18),
    "wood_2": lambda: plain("b0666", 17.80, .4, .1), "wood_3": lambda: plain("b0666", 14.43, .34, .1),
    "tink_3": lambda: plain("b1205", 33.42, .45, .15), "tink_4": lambda: plain("b0411", 4.03, .40, .15, pitch=.68), "metal_3": lambda: plain("b0405", 10.76, .5, .2, .10, .02, pitch=.70),
    "creak_0": lambda: ends(cut("b3205", .27, .85), .02, .3), "creak_1": lambda: ends(cut("b3205", 2.26, .52), .03, .08),
    "door_open": lambda: plain("b1270", .14, .85, .15), "door_close": lambda: plain("b1270", 4.86, .75, .2),
    "bolt_draws": lambda: plain("b0792", 16.22, .75, .15, pitch=1.3, low=90), "bolt_shoots": lambda: plain("b0792", 2.55, .75, .15, pitch=1.3, low=90),
    "rustle_0": lambda: ends(mix(.55, (one(cut("b1221", .84, .55, low=300, high=8000)), 0, 1), (one(cut("b1254", 17.52, .55, low=250, high=8000)), 0, .5)), .01, .3), "rustle_1": lambda: rustle(11.62, .55, 1.0),
    "rustle_2": lambda: rustle(18.10, .52, .45), "rustle_3": lambda: ends(cut("b1221", 1.30, .50, low=250, high=8000), .02, .25),
    "ignite": ignite, "hiss": lambda: ends(dying(mix(1.2, (one(cut("b0145", 1, 1.2, low=300, high=9000)), 0, 1), (one(cut("b0314", 13, 1.2, low=300)), 0, .8)), .24), .004, .35),
    "drip_0": lambda: plain("b1382", 2.02, .135, .04, pitch=.92), "drip_1": lambda: plain("b1382", 5.82, .135, .04, pitch=1.12), "drip_2": lambda: plain("b1382", 8.73, .135, .04, pitch=1.36),
    "splash_0": lambda: plain("b1534", 0, .75, .3), "splash_1": lambda: plain("b1529", .05, .85, .35), "splash_2": lambda: plain("b1533", .1, .85, .4),
    "pane_smash": lambda: ends(start(cut("pane", 0, 2.9)), .0005, .7), "glass_crash": lambda: ends(start(cut("small", 0, 1.7)), .0005, .5),
    "wall_heavy": lambda: ends(start(cut("heavy", 0, .88)), .0005, .3), "wall_light": lambda: ends(start(cut("light", 0, .75)), .0005, .3),
    "splash_3": lambda: ends(start(cut("shallow", 0, 1.9), -34), .002, .7), "plunge_0": lambda: ends(start(cut("deep", 0, 2.5), -34), .002, .9), "plunge_1": lambda: ends(start(cut("b1519", 0, 2.6), -34), .002, .9),
    "bite": lambda: plain("b0407", 9.6, .4, .06, high=9000), "click": lambda: plain("b0026", 1.86, .08, .03), "ding": lambda: plain("b0479", 0, 2.6, 1.2),
    "sizzle_0": lambda: sizzle("b0143", .5, .35, 315.33), "sizzle_1": lambda: sizzle("b0144", 6.2, .28, 22.33),
    "pop_toast": lambda: ends(mix(.4, (plain("b0540", 3.05, .2), 0, 1), (plain("b1198", .19, .3, .1, .08), .012, .7), (plain("b0053", 4.80, .15), .05, .35)), .0005, .1),
    "knife_chop_0": lambda: plain("b2068", 4.17, .2, .08, .07, .03), "knife_chop_1": lambda: plain("b2068", 5.25, .2, .08, .07, .03),
    "lid_0": lambda: ends(mix(.75, (one(start(cut("b0053", 4.42, .6), -30)), 0, .9), (dying(one(cut("b0726", 22.38, .4, 1.25)), .14), .365, .35)), .0008, .2),
    "drawer_0": lambda: ends(start(cut("b1267", .13, .78), -34), .01, .1), "page_0": lambda: ends(cut("b0493", 3.88, .62, low=150), .02, .06),
    "china_0": lambda: plain("b1190", 15.665, .42, .1), "china_1": lambda: plain("b1194", 16.055, .24, .08),
    "mug_0": lambda: ends(mix(.34, (plain("b0627", .22, .33), 0, 1), (plain("b1189", 21.99, .2, .06, .05, high=6000), .016, .3)), .0008, .12),
    "thud_0": lambda: ends(mix(.4, (plain("b0576", 5.07, .28, .1, .07, .10, pitch=.62), 0, 1), (plain("b0095", 9.52, .3, pitch=.6, high=500), .012, .7)), .001, .12),
    "thud_1": lambda: ends(mix(.4, (plain("b0576", 6.92, .19, .1, .06, .08, pitch=.58), 0, 1), (plain("b0095", 4.87, .3, pitch=.55, high=500), .008, .7)), .001, .12),
    "firework_rise_0": lambda: ends(start(cut("launch", .04, 1.45, low=70), -30), .012, .5), "firework_rise_1": lambda: ends(cut("whiz", .345, 1.4, low=300), .03, .5),
    "firework_burst_0": lambda: burst(6.5, 2.3, .55), "firework_burst_1": lambda: burst(21.35, 1.45, .5, seed=2),
    "firework_burst_2": lambda: burst(183.33, 1.6, .6, 3.8, seed=3, pitch=.9), "firework_burst_3": lambda: burst(177.75, 1.75, .9, 3.0, seed=4),
    # What squeaks. Each its own way: rubber with air in it, rubber on glass, a floor, a tap, a bird.
    "toy_0": lambda: plain("b0427", .22, .32, .08), "toy_1": lambda: plain("b0427", 1.64, .34, .08, pitch=.86), "toy_2": lambda: plain("b0427", 3.67, .32, .08, pitch=1.12),
    "duck_0": lambda: plain("b0364", .05, .33, .05), "duck_1": lambda: plain("b0364", 2.18, .37, .06),
    "rubber_0": lambda: ends(cut("b3447", .10, .42, low=250), .008, .10), "rubber_1": lambda: ends(cut("b3450", .42, .40, low=250), .02, .12),
    "sand_0": lambda: ends(cut("b3447", .13, .16, .60, low=250, high=2200), .03, .08), "sand_1": lambda: ends(cut("b3449", .70, .16, .55, low=250, high=2200), .03, .08),
    "rub_0": lambda: ends(cut("b3449", .52, .24, 1.5, low=700), .01, .05), "rub_1": lambda: ends(cut("b3450", .50, .22, 1.6, low=700), .01, .05),
    "chalk_0": lambda: ends(cut("b0541", 9.09, .24, low=350), .002, .05), "chalk_1": lambda: ends(cut("b0541", 11.03, .26, low=350), .002, .05),
    "tap_turns": lambda: ends(cut("b1231", 7.22, .55, low=500), .01, .25),
    "cockatoo_0": lambda: ends(cut("b2780", .08, .55, .72, low=300), .02, .15), "cockatoo_1": lambda: ends(cut("b2784", .02, .58, .74, low=300), .02, .15),
    "rosella_0": lambda: ends(cut("b2772", .10, .78, 1.15, low=600), .01, .08), "rosella_1": lambda: ends(cut("b2769", .17, .62, 1.2, low=600), .01, .10),
    "peep_0": lambda: ends(cut("b0692", 1.14, .20, .5, low=300), .01, .08), "peep_1": lambda: ends(cut("b0693", 1.19, .32, .5, low=300), .01, .08),
    "bell_0": lambda: ends(cut("b0294", .905, 2.6, low=500), .001, .9), "bell_1": lambda: ends(cut("b0295", .085, 1.7, low=500), .001, .6),
    "bike_bell_0": lambda: ends(cut("b0974", .222, 2.4, low=700), .001, .8), "bike_bell_1": lambda: ends(cut("b0974", 4.482, 2.0, low=700), .001, .7),
    "wicker_0": lambda: ends(cut("b0865", .05, .75, low=120), .01, .15), "wicker_1": lambda: ends(cut("b0865", 1.09, .70, low=120), .01, .15),
    "cabinet_0": lambda: ends(cut("b0773", .955, .55, low=60), .001, .2), "cabinet_1": lambda: ends(cut("b0773", 3.285, .55, low=60), .001, .2),
    "zip_0": lambda: ends(cut("b0270", .03, .80, low=120), .005, .08), "boot_0": lambda: ends(cut("b2974", 1.945, .45, low=50), .002, .15), "boot_1": lambda: ends(cut("b2974", 2.705, .45, low=50), .002, .15),
    "chain_0": lambda: ends(cut("b0360", .145, .72, low=200), .002, .2), "chain_1": lambda: ends(cut("b0360", .885, .75, low=200), .002, .2),
    "stone_0": lambda: ends(cut("b1022", .205, .35, low=60), .001, .1), "stone_1": lambda: ends(cut("b1022", 3.105, .35, low=60), .001, .1), "stone_2": lambda: ends(cut("b1022", 1.715, .30, low=60), .001, .1),
    "bag_0": lambda: ends(cut("b0576", .06, .50, low=50), .002, .15), "bag_1": lambda: ends(cut("b0576", .89, .50, low=50), .002, .15),
    "ball_0": lambda: ends(cut("b1825", .05, .42, low=60), .001, .15), "ball_1": lambda: ends(cut("b1826", 0, .30, low=60), .002, .1),
    "ship_bell": lambda: ends(cut("b2703", .475, 2.4, .5, low=150), .0005, 1.6), "clock_strikes": lambda: ends(cut("b3360", 2.985, 5.0, low=60), .002, 2.4), "gong_0": lambda: ends(cut("b1482", .05, 4.2, .75, low=50), .002, 2.6),
    "spark": lambda: ends(cut("b0134", 27.1, .42, low=120), .004, .16),
    "horn": lambda: ends(cut("b0850", .15, .36), .003, .06), "engine_rev": lambda: ends(cut("b0675", 7.62, 3.3, low=45), .08, .8),
    "firework_crackle_0": lambda: crackle(35.75, 2.0, .9, 5), "firework_crackle_1": lambda: crackle(18.0, 1.35, .7, 6),
}
LOOPS = {
    "loop_fire": lambda: loop(cut("b0987", 15.2, 23.1), 21.8, 1.2), "loop_rain": rain, "loop_night": lambda: loop(even(cut("b0114", 12, 14.2, low=170)), 12, 2),
    "loop_pour": lambda: loop(even(cut("b1156", 1.55, 4.0, low=200), .8), 3.4, .6), "loop_fry": lambda: loop(even(cut("b0314", 4, 9.2, low=120)), 8, 1), "loop_simmer": simmer,
    "loop_harbour": harbour, "loop_projector": lambda: loop(cut("super8", 6, 25, low=200), 24, 1), "loop_diningroom": diningroom, "loop_boughs": boughs, "loop_bush": bush,
    "loop_wind": lambda: loop(even(cut("b0147", 60, 34, low=60), 5, .6), 30, 4), "loop_draught": lambda: loop(even(cut("b1715", 92, 30, low=50), 5, .5), 26, 4),
    "loop_sea": lambda: loop(even(cut("b0266", 4, 40, low=50), 9, .5), 36, 4), "loop_leaves": lambda: loop(even(cut("b0659", 18, 32, low=70), 8, .4), 28, 4),
    "loop_hum": lambda: drone(cut("b1157", 3, 14, low=40), 12), "loop_neon": lambda: drone(cut("b2119", .6, 8, low=80), 7),
    "loop_shore": lambda: loop(cut("ribadeo", 286, 38, low=60), 35, 3), "loop_grass": grass, "loop_moon": moon, "loop_pools": pools, "loop_flat": flat,
    "loop_fan": lambda: drone(cut("b1032", 2, 9, pitch=.5, low=40, high=1400), 14, .5), "loop_arena": arena, "loop_evening": lambda: loop(even(cut("b0608", 32, 39, low=50, high=430), 6, .5), 34, 4),  # a street, with the door shut
}


def main():
    for name in sys.argv[1:] or [*ONES, *LOOPS]:
        x, note = fit(name, calm(LOOPS[name]()) if name in LOOPS else ONES[name](), name in LOOPS)
        if name in ONES:
            x = start(x)
            x[:12] *= np.linspace(0, 1, 12)
        out = REPO / f"Assets/Udurgh/Rooms/{HOME[name]}/Audio" if name in HOME else OUT
        out.mkdir(exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", "-c:a", "libvorbis", "-q:a", "4" if name in LOOPS else "5",
                        str(out / f"{name}.ogg")], input=x.astype("<f4").tobytes(), check=True)
        print(f"{name:18s} {len(x) / RATE:6.2f} s  {note}")


if __name__ == "__main__":
    main()
