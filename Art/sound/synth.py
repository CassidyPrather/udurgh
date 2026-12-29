"""The loops and one-shots that no recording does better, made from arithmetic so nobody has to ask where they
came from. The recorded ones are foley.py's. Writes Assets/Udurgh/Shared/Audio/*.ogg.

    uv run --with numpy --with scipy Art/sound/synth.py      (needs ffmpeg on the PATH)
"""
import pathlib, subprocess, sys
import numpy as np
from scipy.signal import butter, sosfilt, lfilter

RATE = 32000
OUT = pathlib.Path(__file__).resolve().parents[2] / "Assets/Udurgh/Shared/Audio"
rng = np.random.default_rng(39)


def t(seconds):
    return np.arange(int(RATE * seconds)) / RATE


def noise(seconds):
    return rng.standard_normal(int(RATE * seconds))


def band(x, low=None, high=None, order=2):
    if low and high:
        sos = butter(order, [low, high], "band", fs=RATE, output="sos")
    elif low:
        sos = butter(order, low, "high", fs=RATE, output="sos")
    else:
        sos = butter(order, high, "low", fs=RATE, output="sos")
    return sosfilt(sos, x)


def pink(seconds):
    b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]
    a = [1, -2.494956002, 2.017265875, -0.522189400]
    return lfilter(b, a, noise(seconds)) * 6


def slow(seconds, rate, low=0.0, high=1.0):
    """A wandering level that meets itself at the ends."""
    n = max(3, int(seconds * rate))
    points = rng.uniform(low, high, n)
    points = np.append(points, points[0])
    x = np.linspace(0, n, int(RATE * seconds), endpoint=False)
    i = x.astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    return points[i] * (1 - f) + points[i + 1] * f


def loop(x, seconds, fade=2.0):
    """Folds the tail over the head, so it can go round for ever."""
    n, f = int(RATE * seconds), int(RATE * fade)
    ramp = np.linspace(0, 1, f)
    out = x[:n].copy()
    out[:f] = x[:f] * np.sqrt(ramp) + x[n:n + f] * np.sqrt(1 - ramp)
    return out


def save(name, x, peak=0.7, quality=4):
    x = x / (np.max(np.abs(x)) + 1e-9) * peak
    OUT.mkdir(parents=True, exist_ok=True)
    channels = 1 if x.ndim == 1 else x.shape[1]
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(RATE), "-ac", str(channels), "-i", "-",
         "-c:a", "libvorbis", "-q:a", str(quality), str(OUT / (name + ".ogg"))],
        input=(x * 32767).astype("<i2").tobytes(), check=True)
    print(name)


def ping(freq, seconds, partials, decay):
    x = np.zeros(int(RATE * seconds))
    time = t(seconds)
    for ratio, level, speed in partials:
        x += level * np.sin(2 * np.pi * freq * ratio * time + rng.uniform(0, 6)) * np.exp(-time * decay * speed)
    x[:48] *= np.linspace(0, 1, 48)
    return x


def wind():
    s = 18
    x = band(pink(s), 90, 700) * slow(s, 0.6, 0.25, 1) + band(noise(s), 500, 1100, 3) * 0.12 * slow(s, 0.8, 0, 1) ** 2
    save("loop_wind", loop(x, 16), 0.5)


def leaves():
    s = 14
    x = band(noise(s), 1800, 8000) * slow(s, 1.2, 0.05, 1) ** 2 * 0.4 + band(pink(s), 120, 900) * slow(s, 0.6, 0.2, 0.6)
    save("loop_leaves", loop(x, 12), 0.4)


def sea():
    s = 26
    time = t(s)
    swell = (0.5 + 0.5 * np.sin(2 * np.pi * time / 8)) ** 2
    lag = (0.5 + 0.5 * np.sin(2 * np.pi * time / 8 - 0.9)) ** 3
    x = band(pink(s), 60, 900) * (0.25 + swell * 0.8) + band(noise(s), 1500, 7000) * lag * 0.16
    save("loop_sea", loop(x, 24, 2), 0.55)


def hum():
    s = 8
    time = t(s)
    x = sum(a * np.sin(2 * np.pi * 60 * k * time + k) for k, a in [(1, .2), (2, 1), (4, .5), (6, .3), (8, .16), (12, .1), (17, .05)])
    x *= 1 + 0.06 * np.sin(2 * np.pi * 0.5 * time) + 0.03 * np.sin(2 * np.pi * 1.25 * time)
    save("loop_hum", x + band(noise(s), 3000, 9000) * 0.02, 0.3)


def strings(freq, seconds, bright=0.5):
    time = t(seconds)
    x = np.zeros_like(time)
    for _ in range(5):
        drift = 1 + rng.uniform(-0.004, 0.004)
        vibrato = 0.0025 * np.sin(2 * np.pi * rng.uniform(4.5, 6) * time + rng.uniform(0, 6))
        phase = 2 * np.pi * np.cumsum(freq * drift * (1 + vibrato)) / RATE
        for k in range(1, 9):
            if freq * k > 7000:
                break
            x += np.sin(k * phase + rng.uniform(0, 6)) / k ** (1.9 - bright)
    return x


def orchestra():
    """An orchestra that never quite starts: it tunes, holds a chord too long, and tunes again."""
    s = 34
    x = np.zeros(int(RATE * s))
    swell = lambda a, b: np.interp(t(s), [a, a + 4, b - 4, b], [0, 1, 1, 0])
    for f in (220, 440, 293.66, 146.83, 659.26):
        x += strings(f, s, 0.4) * swell(rng.uniform(0, 2), rng.uniform(12, 16)) * slow(s, 0.8, 0.2, 1)
    for f in (73.42, 110, 155.56, 220, 277.18, 369.99, 554.37):
        x += strings(f, s, 0.25) * swell(rng.uniform(12, 15), rng.uniform(29, 33)) * slow(s, 0.5, 0.5, 1)
    wet = np.zeros_like(x)
    for delay, level in [(0.031, .6), (0.047, .5), (0.083, .45), (0.131, .4), (0.211, .3), (0.347, .24), (0.553, .16)]:
        wet += np.roll(x, int(delay * RATE)) * level
    x = band(x * 0.4 + wet, 60, 3400)
    save("loop_orchestra", loop(x, 32, 2), 0.6)


def neon():
    s = 6
    time = t(s)
    x = sum(np.sin(2 * np.pi * 120 * k * time) / k ** 1.3 for k in range(1, 24, 2)) * (1 + 0.05 * np.sin(2 * np.pi * time))
    # The filter starts from silence, so the turn that is kept is one it has already heard.
    save("loop_neon", band(np.tile(x, 2), 300, 6000)[len(x):], 0.25)


def crowd():
    """A stage before the show: air, a sub, and one synth pad breathing at 99 to the minute."""
    s, over = 60 / 99 * 24, 2
    time = t(s + over)
    x = band(pink(s + over), 80, 500) * 0.12
    for f, start in [(146.83, 0), (220, 0), (293.66, 1), (369.99, 1), (440, 2), (554.37, 2)]:
        x += strings(f, s + over, 0.7) * (0.5 + 0.5 * np.sin(2 * np.pi * time / (s / 3) + start * 2)) * 0.05
    save("loop_stage", loop(x, s, over), 0.4)


def hall():
    """A big quiet room with snow outside it: air, the wind a long way off, a chord held so softly that it is hardly
    one, and now and then something small ringing on another floor."""
    s = 52
    n = int(RATE * s)
    x = np.zeros(n)
    for i, f in enumerate((110, 164.81, 220, 246.94, 329.63)):
        x += strings(f, s, 0.05) * slow(s, 0.12, 0.1, 1) * 0.035 / (1 + i * 0.5)
    for _ in range(9):
        at = rng.integers(RATE, n - 5 * RATE)
        d = ping(rng.choice([659.26, 739.99, 880, 987.77, 1318.5]), 4, [(1, 1, 1), (2.756, .25, 2)], 1.6)
        x[at:at + len(d)] += d * rng.uniform(0.03, 0.09)
    wet = sum(np.roll(x, int(d * RATE)) * g for d, g in ((.043, .6), (.071, .55), (.113, .5), (.179, .42), (.293, .34), (.467, .26), (.743, .18), (1.13, .11)))
    x = band(x * 0.25 + wet, 90, 3000)
    x = x + band(pink(s), 70, 380) * 0.16 * slow(s, 0.25, 0.7, 1) + band(noise(s), 420, 900, 3) * 0.05 * slow(s, 0.4, 0, 1) ** 2
    save("loop_hall", loop(x, 48, 4), 0.5)


def ones():
    bar = [(1, 1, 1), (2.756, .55, 1.8), (5.404, .28, 3), (8.933, .12, 5)]
    for i, f in enumerate([523.25, 587.33, 659.26, 783.99, 880, 1046.5]):
        save(f"chime_{i}", ping(f, 2.4, bar, 2.6), 0.6)
    bell = [(0.5, .6, .5), (1, 1, 1), (1.19, .7, 1.1), (1.5, .5, 1.5), (2, .6, 1.4), (2.74, .3, 2.4), (3.76, .2, 3)]
    save("bell_deep", ping(196, 5, bell, 0.9), 0.7)

    x = np.zeros(int(RATE * 0.9))
    for _ in range(26):
        at = rng.integers(0, len(x) - 900)
        n = rng.integers(80, 800)
        x[at:at + n] += np.sign(np.sin(2 * np.pi * 120 * np.arange(n) / RATE)) * noise(0.1)[:n] * rng.uniform(.2, 1)
    save("spark", band(x, 900, 9000), 0.5)
    time = t(1.0)
    sweep = np.sin(2 * np.pi * np.cumsum(180 + 420 * np.sin(np.pi * time)) / RATE)
    save("doorway", (band(noise(1.0), 300, 2600) * 0.7 + sweep * 0.25) * np.sin(np.pi * time) ** 2, 0.4)
    time = t(0.5)
    save("pop", np.sin(2 * np.pi * np.cumsum(260 + 700 * np.exp(-time * 30)) / RATE) * np.exp(-time * 16), 0.5)

    # A 2.4 litre four: two firings a turn, and nothing subtle about the exhaust.
    s = 3.2
    time = t(s)
    rpm = np.interp(time, [0, .25, 1.0, 1.35, 2.1, 3.2], [780, 1200, 5200, 4300, 1300, 780])
    turn = 2 * np.pi * np.cumsum(rpm / 60) / RATE
    x = sum(a * np.sin(k * turn + k * k) for k, a in [(1, .35), (2, 1), (4, .7), (6, .45), (8, .3), (10, .2), (14, .1)])
    x = np.tanh(x * 1.6) + band(noise(s), 200, 3000) * 0.10 * rpm / 5000
    save("engine_rev", band(x, 45, 4200) * np.interp(time, [0, .05, 1, 2.6, 3.2], [0, .6, 1, .4, 0]), 0.7)
    s = 0.75
    time = t(s)
    x = sum(np.sin(2 * np.pi * f * k * time) / k for f in (415, 523) for k in range(1, 8))
    save("horn", np.tanh(x) * np.interp(time, [0, .02, .62, .75], [0, 1, 1, 0]), 0.6)
    # The bunny: a squeak that arrives before it is asked for.
    time = t(0.3)
    save("squeak", np.sin(2 * np.pi * np.cumsum(1500 + 900 * np.sin(np.pi * time / 0.3)) / RATE) * np.sin(np.pi * time / 0.3) ** 2, 0.4)



def house():
    """The intercom, what comes after thieves, and a rubber band let go."""
    # Four bells going up, as a department store has them, out of a loudspeaker that was cheap in 1931.
    notes, apart = (349.2, 440.0, 523.3, 698.5), 0.48
    def bells(order, tail):
        x = np.zeros(int(RATE * (apart * len(order) + tail)))
        for k, f in enumerate(order):
            time = t(tail + apart)
            one = sum(a * np.sin(2 * np.pi * f * r * time) * np.exp(-time * d) for r, a, d in ((1, 1, 1.5), (2.0, .28, 2.6), (2.76, .20, 5), (5.4, .10, 11)))
            at = int(RATE * apart * k)
            x[at:at + len(one)] += one * np.minimum(1, time * 500)
        wet = np.concatenate([np.zeros(int(RATE * .031)), x])[:len(x)]
        x = np.tanh((x + .35 * wet) * .8)
        return band(x, 280, 4200) * np.minimum(1, (len(x) - np.arange(len(x))) / (RATE * .25))
    save("four_bells", bells(notes, 1.9), .55)
    click = band(noise(.05), 800, 4000) * np.exp(-t(.05) * 90)
    end = bells((698.5, 523.3), 1.2) * .7
    end[:len(click)] += click * .6
    save("over", end, .4)
    # The line itself: hiss as wide as a telephone, a breath of mains, and dust.
    s = 9
    x = band(noise(s + 1), 500, 3000) * .055 * (.7 + .5 * np.resize(slow(s, 1.5), int(RATE * (s + 1)))) + .012 * np.sin(2 * np.pi * 120 * t(s + 1))
    for _ in range(110):
        at, n = rng.integers(0, len(x) - 700), rng.integers(12, 160)
        x[at:at + n] += rng.standard_normal(n) * np.exp(-np.arange(n) / n * 4) * rng.uniform(.05, .45) ** 1.6
    save("loop_line", loop(band(x, 400, 3600), s, .5), .5)
    # A claw machine's motor, walking.
    s = 4
    time = t(s + .5)
    step = .5 + .5 * np.sin(2 * np.pi * 2 * time)
    turn = 2 * np.pi * np.cumsum(62 + 9 * step) / RATE
    x = np.tanh(sum(np.sin(k * turn) / k for k in (1, 2, 3, 5, 8))) * (.35 + .65 * step ** 2) * .5
    for k in range(int((s + .5) * 2)):
        at = int(RATE * (k * .5 + .02))
        n = min(int(.12 * RATE), len(x) - at)
        tt = np.arange(n) / RATE
        x[at:at + n] += (np.sin(2 * np.pi * 1870 * tt) + .6 * np.sin(2 * np.pi * 3110 * tt)) * np.exp(-tt * 60) * .5
    save("loop_motor", loop(band(x + band(noise(s + .5), 900, 5000) * .05, 50, 6000), s, .5), .55)
    # The machine's own little tune, going down instead of up, on a battery that is going too.
    x = np.zeros(int(RATE * 3.4))
    for k, f in enumerate((1046.5, 987.8, 784.0, 622.3, 466.2)):
        tt = t(1.2)
        f = f * (1 - .035 * k * tt)
        one = (np.sin(2 * np.pi * np.cumsum(f) / RATE) + .3 * np.sin(2 * np.pi * np.cumsum(f * 3) / RATE)) * np.exp(-tt * 4)
        at = int(RATE * (.30 * k + .05 * k * k * .5))
        x[at:at + len(one)] += one[:len(x) - at]
    save("collector_wakes", x, .5)
    tt = t(.9)
    clank = sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * d) for f, d in ((410, 9), (1130, 14), (1790, 18), (2950, 26)))
    save("collector_takes", clank * .6 + band(noise(.9), 200, 3000) * np.exp(-tt * 16), .7)
    # Elastic, and the pin on its way.
    tt = t(.45)
    x = np.sin(2 * np.pi * np.cumsum(150 + 240 * np.exp(-tt * 26)) / RATE) * np.exp(-tt * 15)
    x += .4 * np.sin(2 * np.pi * np.cumsum(320 + 420 * np.exp(-tt * 30)) / RATE) * np.exp(-tt * 22)
    save("twang", x + .35 * band(noise(.45), 1500, 7000) * np.exp(-tt * 45), .6)


def bow():
    """Ceri's: light being gathered, and light being let go."""
    s = 3.2
    time = t(s)
    grown = np.clip(time / .9, 0, 1)
    env = np.interp(time, [0, .05, .9, 1.3, s - .9, s], [0, .10, .75, .55, .42, 0])
    x = np.zeros(len(time))
    # A chord that slides up into place as the string comes back, each voice a little out with itself.
    for f, loud in ((392, .8), (587.3, .6), (740, .45), (1174.7, .35), (1760, .16)):
        for off in (-.0035, .004):
            pitch = f * (1 + off) * (.5 + .5 * (1 - (1 - grown) ** 2.2))
            x += loud * np.sin(2 * np.pi * np.cumsum(pitch) / RATE + rng.uniform(0, 6)) * (1 + .25 * np.sin(2 * np.pi * (5.5 + off * 200) * time))
    x = x / 4 * env
    # Glints, closer and closer together, and higher.
    at, step, notes = .04, .16, (1174.7, 1480, 1760, 2349.3, 2960, 3520, 4698.6)
    k = 0
    while at < 1.05:
        one = ping(notes[min(len(notes) - 1, int(at * 6.4))] * rng.choice((1, 1, 1.5)), .5, [(1, 1, 1), (2.76, .25, 1.8)], 11)
        i = int(at * RATE)
        x[i:i + len(one)] += one[:len(x) - i] * (.10 + .16 * at)
        at, step, k = at + step, max(.045, step * .88), k + 1
    air = band(noise(s), 2500, 9000) * env * .05 * (1 + .5 * np.sin(2 * np.pi * 9 * time))
    save("bow_draws", x + air, .5, 5)

    s = 1.9
    time = t(s)
    # The string, a push of air under it, the light tearing off, and what it leaves ringing behind it.
    x = .75 * np.sin(2 * np.pi * np.cumsum(98 + 190 * np.exp(-time * 24)) / RATE) * np.exp(-time * 11)
    x += .8 * np.sin(2 * np.pi * np.cumsum(46 + 90 * np.exp(-time * 16)) / RATE) * np.exp(-time * 6.5)
    zap = np.cumsum(520 + 3600 * np.exp(-time * 9)) / RATE
    x += (.30 * np.sin(2 * np.pi * zap) + .16 * np.sin(2 * np.pi * zap * 1.507) + .10 * np.sign(np.sin(2 * np.pi * zap * .5))) * np.exp(-time * 6) * np.clip(time * 220, 0, 1)
    x += band(noise(s), 700, 6500) * .22 * np.exp(-time * 7) * np.clip(time * 150, 0, 1)
    for k, f in enumerate((2349.3, 1760, 1480, 1174.7, 880, 740)):
        one = ping(f, 1.2, [(1, 1, 1), (2.76, .3, 1.8), (5.4, .1, 3)], 4.2)
        i = int((.05 + .055 * k) * RATE)
        x[i:i + len(one)] += one[:len(x) - i] * .13
    save("bow_looses", x * np.interp(time, [0, s - .3, s], [1, 1, 0]), .75, 5)


def tops():
    """Spinning tops in a plastic bowl: one going round, the cord pulled, two of them meeting, and one lying down."""
    s = 2.0
    time = t(s + .5)
    x = np.zeros(len(time))
    for f, loud in ((92, .8), (184, .5), (276, .25), (561, .10)):
        x += loud * np.sin(2 * np.pi * f * time + rng.uniform(0, 6)) * (1 + .35 * np.sin(2 * np.pi * 23 * time + f))
    grit = band(noise(s + .5), 900, 5200) * (1 + .7 * np.sin(2 * np.pi * 23 * time)) * .16
    save("loop_top", loop(x * .22 + grit, s, .5), .4)

    time = t(.55)
    teeth = np.cumsum(60 + 150 * np.clip(time / .22, 0, 1)) / RATE
    rip = (np.mod(teeth, 1) < .25) * band(noise(.55), 900, 7000) * np.interp(time, [0, .03, .22, .27, .55], [0, .7, 1, 0, 0])
    whirr = np.sin(2 * np.pi * np.cumsum(120 + 340 * np.clip(time / .24, 0, 1)) / RATE) * np.interp(time, [0, .1, .24, .55], [0, .3, .5, 0])
    snap = band(noise(.55), 1500, 9000) * np.exp(-np.maximum(0, time - .235) * 90) * (time > .235)
    save("top_zip", rip + whirr * .5 + snap * .7, .55)

    for k, (base, wood) in enumerate(((1830, .5), (2210, .4), (1520, .7))):
        time = t(.42)
        x = sum(a * np.sin(2 * np.pi * base * m * time) * np.exp(-time * d) for m, a, d in ((1, .7, 26), (1.63, .5, 34), (2.41, .35, 48), (3.37, .2, 60)))
        x += wood * np.sin(2 * np.pi * np.cumsum(190 + 160 * np.exp(-time * 60)) / RATE) * np.exp(-time * 38)
        save(f"top_clash_{k}", x + band(noise(.42), 1800, 9000) * np.exp(-time * 130) * .8, .6)

    x = np.zeros(int(RATE * 1.0))
    at, gap = 0.0, .17
    while at < .86:         # closer and closer, until it lies still
        one = band(noise(.05), 500, 4200) * np.exp(-t(.05) * 120) + .5 * np.sin(2 * np.pi * 310 * t(.05)) * np.exp(-t(.05) * 90)
        i = int(at * RATE)
        x[i:i + len(one)] += one[:len(x) - i] * (.35 + .65 * (1 - at))
        at, gap = at + gap, max(.022, gap * .80)
    save("top_falls", x, .45)


if __name__ == "__main__":
    makers = [wind, leaves, sea, hum, orchestra, neon, crowd, hall, ones, house, bow, tops]
    wanted = set(sys.argv[1:])
    for make in makers:
        if not wanted or make.__name__ in wanted:
            make()
