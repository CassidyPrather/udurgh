"""The birds outside, four claws down a post, and a bell in a ball. Writes Assets/Udurgh/Rooms/CatTower/Audio.

    uv run --with numpy --with scipy Art/rooms/CatTower/make_sounds.py      (needs ffmpeg on the PATH)

The tools are Art/sound/synth.py's; only where it puts things is changed.
"""
import pathlib
import sys

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "Art/sound"))
import synth
from synth import RATE, band, loop, noise, pink, save, slow, t

synth.OUT = REPO / "Assets/Udurgh/Rooms/CatTower/Audio"
synth.rng = rng = np.random.default_rng(1804)


def birds():
    """A garden on the other side of glass: tits, a sparrow with one thing to say, and somebody further off."""
    s = 34
    n = int(RATE * (s + 2))
    x = np.zeros(n)

    def chirp(at, f0, f1, long, loud, bow=0.0):
        tt = np.arange(int(long * RATE)) / RATE
        k = tt / long
        f = f0 + (f1 - f0) * k + bow * np.sin(np.pi * k)
        one = np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.sin(np.pi * k) ** .7 * loud
        i = int(at * RATE)
        x[i:i + len(one)] += one[:max(0, n - i)]
    for start in (1.2, 9.4, 17.9, 26.6):  # a great tit: tea-cher, tea-cher, tea-cher
        for k in range(rng.integers(3, 6)):
            chirp(start + k * .42, 4300, 4150, .13, .42)
            chirp(start + k * .42 + .18, 3250, 3150, .17, .34)
    for start in (5.6, 14.2, 22.8, 31.0):  # a blue tit: two high, and down the stairs
        for k in range(2):
            chirp(start + k * .17, 7000, 6800, .11, .20)
        for k in range(rng.integers(5, 9)):
            chirp(start + .40 + k * .075, 5300 - k * 40, 4700 - k * 40, .055, .17)
    at = .6
    while at < s - .5:
        chirp(at, rng.uniform(2700, 3300), rng.uniform(3300, 4100), rng.uniform(.07, .13), rng.uniform(.03, .10), rng.uniform(-300, 700))
        at += rng.exponential(.9) + .25
    far = np.roll(x, int(.061 * RATE)) * .35 + np.roll(x, int(.113 * RATE)) * .22 + np.roll(x, int(.197 * RATE)) * .13
    x = band(x + far, 1200, 7600, 1) + band(pink(s + 2), 150, 900) * .05 * np.resize(slow(s, .7, .3, 1), n)
    save("loop_birds", loop(x, s, 2), .45)


def scratch():
    """Three strokes, each a run of small tears."""
    for take in range(2):
        s = 1.05
        n = int(RATE * s)
        x = np.zeros(n)
        for stroke in range(3 + take):
            a = .03 + stroke * (.29 - .05 * take)
            i, m = int(a * RATE), int(.19 * RATE)
            k = np.arange(m) / m
            grit = np.zeros(m)
            for _ in range(150):
                j, q = rng.integers(0, m - 260), rng.integers(30, 250)
                grit[j:j + q] += rng.standard_normal(q) * np.exp(-np.arange(q) / q * 5) * rng.uniform(.2, 1)
            x[i:i + m] += grit * np.sin(np.pi * k) ** .6 * (.7 + .3 * k)
        save(f"scratch_{take}", band(x, 500 + 200 * take, 5200), .5)


def jingle():
    """A bell the size of a pea, in a cage."""
    s = .9
    x = np.zeros(int(RATE * s))
    for k in range(9):
        a = .02 + .055 * k + rng.uniform(-.012, .012)
        i = int(a * RATE)
        tt = np.arange(len(x) - i) / RATE
        f = rng.choice([5150, 5480, 6020])
        x[i:] += sum(g * np.sin(2 * np.pi * f * q * tt) * np.exp(-tt * d) for q, g, d in ((1, 1, 16), (1.34, .5, 24), (1.71, .3, 30))) * rng.uniform(.35, 1) * .86 ** k
    save("jingle", x, .4)


if __name__ == "__main__":
    for make in (birds, scratch, jingle):
        make()
