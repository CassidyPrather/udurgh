"""What the instruments on the stage sound like. Cut from two libraries that are CC0: the Versilian Community Sample Library
(drums and cymbals) and FreePats (guitar, bass and electric piano). Writes Assets/Udurgh/Rooms/MikuStage/Audio/*.ogg.

    uv run --no-project --with numpy --with scipy --with soundfile python Art/sound/band.py      (needs ffmpeg on the PATH)

The recordings are kept in Art/.cache/band. None of them is in the repository.
"""
import math, pathlib, subprocess, urllib.parse, urllib.request
import numpy as np, soundfile as sf
from scipy.signal import butter, resample_poly, sosfilt

REPO = pathlib.Path(__file__).resolve().parents[2]
OUT = REPO / "Assets/Udurgh/Rooms/MikuStage/Audio"
CACHE = REPO / "Art/.cache/band"
VCSL = "https://raw.githubusercontent.com/sgossner/VCSL/master/"
FREE = "https://raw.githubusercontent.com/freepats/"
SKIN, BRASS = VCSL + "Membranophones/Struck Membranophones/", VCSL + "Idiophones/Struck Idiophones/"
GUITAR = FREE + "electric-guitar-FSBS-clean/main/samples/bridge/"
BASS = FREE + "electric-bass-YR/main/samples/pick/"
TINES = FREE + "fm-piano1/main/samples/"
RATE = 48000


def take(url):
    """A recording as one channel, from where it is struck."""
    kept = CACHE / urllib.parse.quote(url.split(".com/")[1], safe="").replace("%", "_")
    if not kept.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(urllib.parse.quote(url, safe=":/")) as r:
            kept.write_bytes(r.read())
    x, rate = sf.read(kept, always_2d=True)
    x = x.mean(1)
    if rate != RATE:
        g = math.gcd(rate, RATE)
        x = resample_poly(x, RATE // g, rate // g)
    first = np.argmax(np.abs(x) > .06 * np.abs(x).max())
    return x[max(0, first - int(.0015 * RATE)):]


def pitched(x, semitones):
    """Faster, and so higher."""
    if not semitones:
        return x
    by = 2 ** (semitones / 12)
    at = np.arange(0, len(x) - 1, by)
    return np.interp(at, np.arange(len(x)), x)


def held(x, seconds, tau=None, fade=.25):
    """So long, dying as slowly as tau, and quiet by its end."""
    n = int(seconds * RATE)
    x = np.pad(x, (0, max(0, n - len(x))))[:n].copy()
    if tau:
        x *= np.exp(-np.arange(n) / RATE / tau)
    f = int(min(fade, seconds / 2) * RATE)
    x[-f:] *= np.cos(np.linspace(0, math.pi / 2, f)) ** 2
    x[:24] *= np.linspace(0, 1, 24)
    return x


def only(x, low=None, high=None):
    if low:
        x = sosfilt(butter(2, low, "high", fs=RATE, output="sos"), x)
    if high:
        x = sosfilt(butter(2, high, "low", fs=RATE, output="sos"), x)
    return x


def one(x):
    return x / np.abs(x).max()


def layers(*all_):
    out = np.zeros(max(len(x) for x in all_))
    for x in all_:
        out[:len(x)] += x
    return out


def save(name, x, loud=.12):
    """loud: the loudest twentieth of a second. No peak goes over .85: it is bent, not cut."""
    n = int(.05 * RATE)
    power = np.sqrt(np.convolve(x ** 2, np.ones(n) / n, "valid").max())
    x = x * loud / power
    x = np.where(np.abs(x) > .6, np.sign(x) * (.6 + .25 * np.tanh((np.abs(x) - .6) / .25)), x)
    OUT.mkdir(parents=True, exist_ok=True)
    raw = CACHE / "out.wav"
    sf.write(raw, x, RATE, subtype="PCM_24")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-map_metadata", "-1", "-c:a", "libvorbis", "-q:a", "5", str(OUT / f"{name}.ogg")], check=True)
    f = np.abs(np.fft.rfft(x[:RATE] * np.hanning(len(x[:RATE]))))
    print(f"{name:10} {len(x) / RATE:.2f} s  peak {np.abs(x).max():.2f}  strongest {np.argmax(f) * RATE / len(x[:RATE]):.0f} Hz")


def drums():
    # A concert drum, tuned up and shut up, with the knock of the beater from a tom.
    big, head = take(SKIN + "Bass Drum 2/bassdrum_hit_f.wav"), take(SKIN + "Tom 2/Stick/TomL_HitS_v4_rr1_Mid.wav")
    save("kick", layers(one(held(pitched(only(big, None, 900), 5), .55, .13)), .30 * one(held(only(head, 1200, 6000), .06, .012))), .20)
    for i in (0, 1):
        save(f"snare_{i}", held(take(SKIN + f"Snare Drum, Modern 1/Snare2_HitSN_v{(7, 6)[i]}_rr{i + 1}_Mid.wav"), .7, .22), .14)
    save("tom_high", held(take(SKIN + "Tom 1/Stick/TomH_HitS_v4_rr1_Mid.wav"), 1.0, .30), .15)
    save("tom_mid", held(pitched(take(SKIN + "Tom 1/Stick/TomH_HitS_v4_rr2_Mid.wav"), -3), 1.1, .32), .15)
    save("tom_low", held(pitched(take(SKIN + "Tom 2/Stick/TomL_HitS_v4_rr2_Mid.wav"), -4), 1.3, .38), .16)
    for i in (0, 1):
        save(f"hat_{i}", held(only(take(BRASS + f"Hi-Hat Cymbal/HiHat_HitC_v3_rr{i + 1}_Mid.wav"), 300), .35, .09), .065)
    save("hat_open", held(only(take(BRASS + "Hi-Hat Cymbal/HiHat_HitO_rr1_Mid.wav"), 300), .9, .30), .075)
    save("crash", held(only(take(BRASS + "Suspended Cymbal 1/susCymb1_hit_stick_f1.wav"), 200), 3.2, 1.0, .8), .11)
    save("ride", held(only(take(BRASS + "Suspended Cymbal 1/susCymb1_hit_bell_mf1.wav"), 250), 2.4, .8, .6), .075)


# The guitar's recordings that are used, as semitones over the C below its own low E (which one string is let down to).
STRINGS = {0: "C2_s1_02", 9: "A2_s2_02", 12: "C3_s2_02", 14: "D3_s3_02", 23: "B3_s5_02", 25: "C#4_s5_02", 35: "B4_s6_02"}


def note(n, seconds=2.6):
    near = min(STRINGS, key=lambda k: (abs(k - n), k > n))
    return held(pitched(take(GUITAR + STRINGS[near] + ".flac"), n - near), seconds, 1.1, .6)


def strum(notes, gap=.013):
    """The strings of a chord one after another, a little warmer than clean, with a slow chorus on it."""
    rng = np.random.default_rng(sum(notes))
    parts = []
    for i, n in enumerate(notes):
        late = int((i * gap + rng.uniform(0, .003)) * RATE)
        parts.append(np.pad(one(note(n)) * rng.uniform(.8, 1), (late, 0)))
    x = one(layers(*parts))
    x = np.tanh(1.5 * x) / 1.5
    t = np.arange(len(x))
    wet = np.interp(t - (.011 + .0028 * np.sin(2 * np.pi * .8 * t / RATE)) * RATE, t, x, left=0)
    return only(x + .55 * wet, 90, 6500)


def guitar():
    # In D, for that is what loop_stage hums.
    for name, notes in {"strum_g": (7, 14, 19, 23, 26, 30), "strum_a": (9, 16, 21, 25, 28, 33), "strum_fsm": (6, 13, 18, 21, 28, 30), "strum_bm": (11, 18, 23, 26, 30)}.items():
        save(name, held(strum(notes), 2.1, .9, .5), .12)


def bass():
    for name in ("F#", "G", "A", "B"):
        save("bass_" + name.lower().replace("#", "s"), held(only(take(BASS + name + ".flac"), 35, 3800), 1.2, .6, .3), .17)


def keys():
    """Every sixth key. The ones between are these played faster or slower. key_24 is the C two octaves over the lowest."""
    for i in range(10):
        n = 6 * i
        save(f"tine_{n}", held(take(TINES + f"{'C' if i % 2 == 0 else 'F#'}{2 + i // 2}v80.flac"), 1.9, .8, .6), .12)


drums(), guitar(), bass(), keys()
