"""Sounds cut from recordings, and some mixed from several: BigSoundBank's (bigsoundbank.com), which are CC0.
Writes Assets/Udurgh/Shared/Audio/*.ogg.

    uv run --with numpy --with scipy --with soundfile --with pyloudnorm Art/sound/foley.py [names]      (needs ffmpeg on the PATH)

The recordings come from the mirror at cc0.cor.home, which only answers on Cor's network (UDURGH_CC0 names another), and
are kept in Art/.cache. None of them is in the repository. A new recording needs its number in CREDITS.md.
"""
import json, math, os, pathlib, subprocess, sys, urllib.parse, urllib.request
import numpy as np, soundfile as sf, pyloudnorm
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import butter, resample_poly, sosfiltfilt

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
    "rustle_0": (-8, -24.3), "rustle_1": (-7.8, -23.6), "ignite": (-4.3, -17.3), "hiss": (-7.6, -20.2), "drip_0": (-6.2, -24.1), "drip_1": (-6.3, -23.6), "drip_2": (-6.1, -23.3),
    "splash_0": (-3.9, -20.1), "splash_1": (-3.7, -19), "splash_2": (-4.1, -18.5), "bite": (-4.2, -24.4), "click": (-.9, -29.5), "ding": (-4.2, -14.7),
    "loop_fire": (-3.6, -30.1), "loop_rain": (-4.9, -16.4), "loop_pour": (-6.1, -22.7), "loop_night": (-9.4, -22.8),
    "loop_fry": (-6, -24), "loop_simmer": (-6, -25), "sizzle_0": (-5, -20.5), "sizzle_1": (-5, -20.5), "pop_toast": (-2, -27), "knife_chop_0": (-2, -28), "knife_chop_1": (-2, -28),
    "lid_0": (-3, -23), "drawer_0": (-3, -21), "page_0": (-6, -25), "thud_0": (-3, -21), "thud_1": (-3, -21),
    "china_0": (-3.5, -24.5), "china_1": (-7, -24.5), "mug_0": (-5, -25),
}
# How far a tail may be brought up. Only for recordings with nothing behind the sound.
SOFT = {"tink_0": .5, "tink_1": .5, "tink_2": .5, "wood_0": .4, "wood_1": .4, "ding": .3, "drip_0": .1, "drip_1": .1, "drip_2": .1, "hiss": .1, "sizzle_0": 0, "sizzle_1": 0}


def fetch(source):
    """The recording with BigSoundBank's number, b0726 for 726."""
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


def cut(source, start=0, length=None, pitch=1.0, low=40, high=None):
    """Mono, at our rate. pitch: as a tape played faster."""
    if source not in have:
        x, r = sf.read(fetch(source), always_2d=True)
        x = x.mean(1)
        g = math.gcd(r, RATE)
        have[source] = resample_poly(x, RATE // g, r // g) if r != RATE else x
    x = have[source][int(start * RATE):None if length is None else int((start + length) * RATE)]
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


def even(x, seconds=1.5):
    """Takes the slow rise and fall out of a bed."""
    n = int(seconds * RATE)
    e = np.sqrt(uniform_filter1d(x * x, n, mode="nearest")) + 1e-9
    return x * np.median(e) / e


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


ONES = {
    "glass_0": lambda: plain("b1204", 16.27, .26), "glass_1": lambda: plain("b1205", 30.33, .34, .1), "glass_2": lambda: ends(mix(.3, (one(cut("b1301", 2.17, .1)), 0, .8),
        (plain("b1201", 2.33, .3), .001, .9), (plain("b0050", 6.85, .12), 0, .6)), .0005, .08),
    "glass_smash": glass_smash, "china_smash": china_smash, "wood_smash": wood_smash, "ice_sets": ice_sets, "bulb_pop": bulb_pop,
    "plate_0": lambda: plain("b0726", 315.33, .5, .12, .12, .03), "plate_1": lambda: plain("b0726", 22.33, .5, .12, .12, .03),
    "tink_0": lambda: plain("b1205", .29, .33, .1), "tink_1": lambda: plain("b0411", 39.42, .30, .15, pitch=.62), "tink_2": lambda: plain("b0411", 25.40, .33, .15, pitch=.74),
    "metal_0": lambda: plain("b0405", 3.8, .5, .2, .10, .02, pitch=.75), "metal_1": lambda: plain("b0406", 9.68, .45, .2, .08, .02, pitch=.72), "metal_2": lambda: plain("b0403", 4.05, .5, .2, .08, .02, pitch=.68),
    "wood_0": lambda: plain("b0095", 9.52, .4, .1), "wood_1": lambda: plain("b0666", 5.71, .4, .1),
    "creak_0": lambda: ends(cut("b3205", .27, .85), .02, .3), "creak_1": lambda: ends(cut("b3205", 2.26, .52), .03, .08),
    "door_open": lambda: plain("b1270", .14, .85, .15), "door_close": lambda: plain("b1270", 4.86, .75, .2),
    "bolt_draws": lambda: plain("b0792", 16.22, .75, .15, pitch=1.3, low=90), "bolt_shoots": lambda: plain("b0792", 2.55, .75, .15, pitch=1.3, low=90),
    "rustle_0": lambda: ends(mix(.55, (one(cut("b1221", .84, .55, low=300, high=8000)), 0, 1), (one(cut("b1254", 17.52, .55, low=250, high=8000)), 0, .5)), .01, .3), "rustle_1": lambda: rustle(11.62, .55, 1.0),
    "ignite": ignite, "hiss": lambda: ends(dying(mix(1.2, (one(cut("b0145", 1, 1.2, low=300, high=9000)), 0, 1), (one(cut("b0314", 13, 1.2, low=300)), 0, .8)), .24), .004, .35),
    "drip_0": lambda: plain("b1382", 2.02, .135, .04, pitch=.92), "drip_1": lambda: plain("b1382", 5.82, .135, .04, pitch=1.12), "drip_2": lambda: plain("b1382", 8.73, .135, .04, pitch=1.36),
    "splash_0": lambda: plain("b1534", 0, .75, .3), "splash_1": lambda: plain("b1529", .05, .85, .35), "splash_2": lambda: plain("b1533", .1, .85, .4),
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
}
LOOPS = {
    "loop_fire": lambda: loop(cut("b0987", 15.2, 23.1), 21.8, 1.2), "loop_rain": rain, "loop_night": lambda: loop(even(cut("b0114", 12, 14.2, low=170)), 12, 2),
    "loop_pour": lambda: loop(even(cut("b1156", 1.55, 4.0, low=200), .8), 3.4, .6), "loop_fry": lambda: loop(even(cut("b0314", 4, 9.2, low=120)), 8, 1), "loop_simmer": simmer,
}


def main():
    for name in sys.argv[1:] or [*ONES, *LOOPS]:
        x, note = fit(name, calm(LOOPS[name]()) if name in LOOPS else ONES[name](), name in LOOPS)
        if name in ONES:
            x = start(x)
            x[:12] *= np.linspace(0, 1, 12)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", "-c:a", "libvorbis", "-q:a", "4" if name in LOOPS else "5",
                        str(OUT / f"{name}.ogg")], input=x.astype("<f4").tobytes(), check=True)
        print(f"{name:13s} {len(x) / RATE:6.2f} s  {note}")


if __name__ == "__main__":
    main()
