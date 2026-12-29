"""Draws the grey stone of the fire ring and the pebbles: hw_stone_c.jpg and its relief, hw_stone_n.jpg. They repeat.

    uv run --with pillow --with numpy Art/rooms/HallowingWood/make_stone.py
"""
import pathlib

import numpy as np
from PIL import Image

OUT = pathlib.Path(__file__).resolve().parents[3] / "Assets/Udurgh/Rooms/HallowingWood/Textures"
N = 512
rng = np.random.default_rng(12)
f = np.hypot(np.fft.fftfreq(N)[:, None] * N, np.fft.fftfreq(N)[None] * N)


def cloud(low, high, fall=1.0):
    """Noise without a seam, of waves between so many and so many to the picture. Its spread is 1."""
    band = np.where((f >= low) & (f <= high), 1 / np.maximum(f, 1) ** fall, 0)
    out = np.fft.ifft2(np.fft.fft2(rng.normal(size=(N, N))) * band).real
    return out / out.std()


broad, mid, grain, fine = cloud(1, 7), cloud(8, 40, .8), cloud(50, 130, .2), cloud(130, 256, 0)
base = np.array([128, 127, 121.]) + broad[..., None] * np.array([15, 14, 12.]) + mid[..., None] * np.array([11, 11, 11.])
dark, light = np.clip(grain - .9, 0, 1.2)[..., None], np.clip(cloud(45, 120, .2) - 1.1, 0, 1.2)[..., None]
rust = np.clip(cloud(1, 9) - 1.0, 0, 1)[..., None]
base = base * (1 - .42 * dark) + light * 46 + fine[..., None] * 4
base = base * (1 - .5 * rust) + np.array([128, 104, 78.]) * .5 * rust
cracks = np.clip(1 - np.abs(cloud(2, 16, 1.2)) * 26, 0, 1) * np.clip(cloud(1, 6) - .2, 0, 1)
base *= 1 - .5 * cracks[..., None]
Image.fromarray(np.clip(base, 0, 255).astype("uint8")).save(OUT / "hw_stone_c.jpg", quality=91)
high = mid * 1.9 + grain * .34 + broad * 2.2 - cracks * 2.5 - dark[..., 0] * .4
dx, dy = (np.roll(high, 1, 1) - np.roll(high, -1, 1)) * .32, (np.roll(high, -1, 0) - np.roll(high, 1, 0)) * .32
long = np.sqrt(dx ** 2 + dy ** 2 + 1)
Image.fromarray((np.stack([dx / long, dy / long, 1 / long], -1) * 127.5 + 127.5).astype("uint8")).save(OUT / "hw_stone_n.jpg", quality=92)
