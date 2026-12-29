"""Draws what is inside bread: big holes and small ones, pulled a little the way the dough rose. Nothing in it is from elsewhere.

    uv run --with pillow --with numpy Art/rooms/Burrow/crumb.py

Writes crumb_c.jpg and crumb_n.jpg to Assets/Udurgh/Rooms/Burrow/Textures."""
import pathlib

import numpy as np
from PIL import Image

FOLDER = pathlib.Path(__file__).resolve().parents[3] / "Assets/Udurgh/Rooms/Burrow/Textures"
N = 256
dice = np.random.default_rng(7)


def soft(size):
    """Noise that repeats, from waves about this many pixels long."""
    f = np.hypot(np.fft.fftfreq(N)[:, None], np.fft.rfftfreq(N)[None])
    a = np.fft.irfft2(np.fft.rfft2(dice.standard_normal((N, N))) * np.exp(-(f * size) ** 2 * 2), (N, N))
    return a / a.std()


y, x = np.mgrid[:N, :N]
height = np.ones((N, N))
bend = soft(26) * 1.6, soft(26) * 1.6
for few, small, big in ((22, 6, 11), (120, 3, 6), (1100, 1.2, 2.8)):
    for _ in range(few):
        r, long_, a = dice.uniform(small, big), dice.uniform(1.0, 1.7), dice.normal(1.5, .5)
        dx, dy = ((q - dice.uniform(0, N) + b + N / 2) % N - N / 2 for q, b in zip((x, y), bend))
        u, v = dx * np.cos(a) + dy * np.sin(a), dy * np.cos(a) - dx * np.sin(a)
        hole = np.clip(1 - np.hypot(u / long_, v) / r, 0, 1)
        height = np.minimum(height, 1 - hole ** .8 * min(1, r / 8 + .25))
height += .035 * soft(3)
tone = np.clip(.64 + .33 * height + .010 * soft(40), 0, 1)
Image.fromarray((np.stack([tone ** p for p in (.75, 1.0, 1.45)], -1) * 255).astype("uint8")).save(FOLDER / "crumb_c.jpg", quality=88)
gx, gy = ((np.roll(height, -1, k) - np.roll(height, 1, k)) * 2.2 for k in (1, 0))
n = np.stack([-gx, gy, np.ones_like(gx)], -1)
n /= np.linalg.norm(n, axis=-1, keepdims=True)
Image.fromarray(((n * .5 + .5) * 255).astype("uint8")).save(FOLDER / "crumb_n.jpg", quality=90)
