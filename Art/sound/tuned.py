"""Things that ring: six notes, each as a tube, a plucked thread, a jar, a pail, a wooden bar, a music box, something that
grows, and a key. Every one is the modes of the thing itself, struck where such a thing is struck. Writes
Assets/Udurgh/Shared/Audio/{chime,thread,jar,pail,bar,comb,glow,key}_{0..5}.ogg.

    uv run --with numpy --with scipy Art/sound/tuned.py [voice...]      (needs ffmpeg on the PATH)
"""
import pathlib, subprocess, sys, zlib
import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

RATE = 44100
OUT = pathlib.Path(__file__).resolve().parents[2] / "Assets/Udurgh/Shared/Audio"
NOTES = [523.25, 587.33, 659.26, 783.99, 880, 1046.5]
LOUD = .19  # the loudest twentieth of a second, the same for all of them


def t(seconds):
    return np.arange(int(RATE * seconds)) / RATE


def band(x, low, high):
    return sosfilt(butter(2, [low, high], "band", fs=RATE, output="sos"), x)


def rung(time, freq, modes, rng, spread=0.0):
    """modes: (ratio, level, how many e-foldings a second). spread: Hz between the two halves of each, for no tube is round."""
    x = np.zeros_like(time)
    for ratio, level, fall in modes:
        f = freq * ratio
        if f > 15000:
            continue
        for side, share in ((-.5, .55), (.5, .45)):
            x += share * level * np.sin(2 * np.pi * (f + side * spread * (.6 + .8 * rng.random())) * time + rng.uniform(-.4, .4)) * np.exp(-time * fall)
    return x


def tap(time, rng, low, high, fall, rise=.0004):
    """What touches it: a moment of noise, as bright as it is hard."""
    return band(rng.standard_normal(len(time)), low, high) * np.exp(-time * fall) * np.minimum(1, time / rise)


def chime(f, i, rng):
    """An aluminium tube, hung where it does not mind, and a wooden clapper."""
    time = t(3.4)
    x = rung(time, f, [(1, .62, 1.5), (2.756, .80, 2.1), (5.404, .42, 3.8), (8.933, .20, 7), (13.34, .09, 13)], rng, .9)
    return x + tap(time, rng, 1500, 6500, 420) * .9 + .30 * np.sin(2 * np.pi * 1240 * time) * np.exp(-time * 150)


def thread(f, i, rng):
    """Thick yarn, pulled tight and plucked with a finger: dull at once, sharp for a moment, and the frame it is on."""
    time = t(1.9)
    bend = f * (1 + .012 * np.exp(-time * 26))
    turn = 2 * np.pi * np.cumsum(bend) / RATE
    x = np.zeros_like(time)
    for k in range(1, 15):
        if f * k > 9000:
            break
        level = abs(np.sin(np.pi * k * .21)) / k ** 1.15
        x += level * np.sin(k * turn * (1 + .00022 * k * k)) * np.exp(-time * (2.6 + .62 * k ** 1.55))
    x *= 1 - np.exp(-time * 900)
    x += .22 * np.sin(2 * np.pi * 172 * time) * np.exp(-time * 34) + .12 * np.sin(2 * np.pi * 311 * time) * np.exp(-time * 40)
    return x + tap(time, rng, 350, 2200, 190, .002) * .5


def jar(f, i, rng):
    """A preserving jar with some water in it, and a drop that lands."""
    time = t(1.6)
    x = rung(time, f, [(1, .55, 5.2), (2.32, .62, 6.8), (4.25, .40, 10), (6.63, .24, 17), (9.38, .13, 27), (12.2, .06, 40)], rng, 2.4)
    # The water in it moves, and the note with it.
    x *= 1 + .10 * np.sin(2 * np.pi * 7.5 * time) * np.exp(-time * 4)
    late = np.maximum(0, time - .012)
    plop = np.sin(2 * np.pi * np.cumsum(620 + 60 * i + 900 * late * 9) / RATE) * np.exp(-late * 46) * (time > .012)
    return x + tap(time, rng, 2600, 11000, 900) * .7 + .34 * plop


def pail(f, i, rng):
    """A tin pail under a leak: a thin bottom that rattles, a wide mouth, and nothing that lasts."""
    time = t(1.0)
    modes = [(.5, .34, 15), (1, .85, 9), (1.41, .5, 13), (1.94, .46, 14), (2.52, .44, 17), (3.17, .36, 19), (3.9, .30, 24), (4.86, .24, 29), (6.1, .18, 36), (7.7, .12, 46), (9.6, .08, 60)]
    x = rung(time, f, [(r * rng.uniform(.985, 1.015) if r > 1 else r, level * rng.uniform(.7, 1.2), fall) for r, level, fall in modes], rng, 6)
    # The handle.
    at = np.maximum(0, time - .055)
    x += .06 * np.sin(2 * np.pi * 3170 * at) * np.exp(-at * 60) * (time > .055)
    return x + tap(time, rng, 900, 8000, 260) * .9


def bar(f, i, rng):
    """A bar of rosewood, tuned from beneath as they are, a pipe under it and a mallet of wound yarn."""
    time = t(1.5)
    x = rung(time, f, [(1, 1, 5.4), (3.98, .26, 16), (9.4, .10, 44), (16.1, .03, 90)], rng, .4)
    x *= 1 - .75 * np.exp(-time * 900)
    x += .12 * np.sin(2 * np.pi * f / 2 * time) * np.exp(-time * 20)
    return x + tap(time, rng, 250, 1900, 150, .0015) * .45


def comb(f, i, rng):
    """A music box: a steel tooth let go by a pin, screwed to a small wooden box that answers."""
    time = t(3.0)
    x = rung(time, f, [(1, .85, 1.9), (2.0, .16, 2.6), (6.27, .30, 5.5), (17.55, .05, 24)], rng, .35)
    x += rung(time, f * 2, [(1, .20, 2.4)], rng, .5)
    box = sum(a * np.sin(2 * np.pi * g * time + g) * np.exp(-time * d) for g, a, d in ((236, .16, 38), (418, .13, 46), (705, .08, 62)))
    return room(x + box + tap(time, rng, 2200, 9000, 800) * .35, rng, .9, .10)


def glow(f, i, rng):
    """Nothing that is known on Earth: it swells instead of being struck, leans up into its note, and breathes."""
    time = t(3.2)
    lean = f * (1 - .030 * np.exp(-time * 9))
    turn = 2 * np.pi * np.cumsum(lean * (1 + .0022 * np.sin(2 * np.pi * 4.6 * time + i))) / RATE
    rise = 1 - np.exp(-time * 38)
    # A bell that rings itself: how rich it is dies away faster than how loud.
    x = np.sin(turn + 1.7 * np.exp(-time * 3.2) * np.sin(1.4983 * turn)) + .55 * np.sin(1.003 * turn + .9 * np.exp(-time * 2.0) * np.sin(3.01 * turn))
    x = x * rise * np.exp(-time * 2.0) * (1 + .16 * np.sin(2 * np.pi * 5.3 * time) * np.minimum(1, time * 2))
    breath = band(rng.standard_normal(len(time)), f * .94, f * 1.07) + .5 * band(rng.standard_normal(len(time)), f * 2.9, f * 3.1)
    return room(x + breath * 1.1 * (time * 16) * np.exp(-time * 7), rng, 1.6, .16)


def key(f, i, rng):
    """A key on something with a cable in it."""
    time = t(1.5)
    x = np.zeros_like(time)
    for off, share in ((-.0035, .5), (.0035, .5), (-.5, .22)):
        g = f * (1 + off)
        for k in range(1, 26):
            if g * k > 14000:
                break
            # The filter shuts: high ones go first.
            x += share * np.sin(2 * np.pi * g * k * time + k * off * 40) / k * np.exp(-time * (3.4 + .55 * k ** 1.35))
    x *= np.minimum(1, time / .002)
    # Once more, softer, an eighth later.
    late = int(RATE * .19)
    x[late:] += .26 * x[:-late].copy()
    return room(x, rng, .5, .07)


def room(x, rng, seconds, much):
    """A little of the place it is in."""
    n = int(RATE * seconds)
    tail = rng.standard_normal(n) * np.exp(-np.arange(n) / RATE * 6.9 / seconds)
    tail = band(tail, 250, 6000)
    wet = fftconvolve(x, tail)[:len(x)]
    return x + wet / (np.max(np.abs(wet)) + 1e-9) * np.max(np.abs(x)) * much


def save(name, x):
    n = len(x)
    fade = int(RATE * .12)
    x = x - np.mean(x)
    x[:16] *= np.linspace(0, 1, 16)
    x[n - fade:] *= np.cos(np.linspace(0, np.pi / 2, fade)) ** 2
    w = int(RATE * .05)
    loud = np.sqrt(np.convolve(x ** 2, np.ones(w) / w, "valid").max())
    x = x * LOUD / loud
    most = np.max(np.abs(x))
    if most > .8:
        # The first knock only. What rings is as loud as in the others.
        x = np.where(np.abs(x) > .5, np.sign(x) * (.5 + .3 * np.tanh((np.abs(x) - .5) / .3)), x)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i", "-",
                    "-c:a", "libvorbis", "-q:a", "3", str(OUT / (name + ".ogg"))], input=(x * 32767).astype("<i2").tobytes(), check=True)
    print(name, f"{most:.2f}")


if __name__ == "__main__":
    voices = [chime, thread, jar, pail, bar, comb, glow, key]
    wanted = set(sys.argv[1:])
    for voice in voices:
        if wanted and voice.__name__ not in wanted:
            continue
        for i, f in enumerate(NOTES):
            save(f"{voice.__name__}_{i}", voice(f, i, np.random.default_rng(zlib.crc32(f"{voice.__name__}{i}".encode()))))
