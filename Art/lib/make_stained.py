"""Shared/Textures/stained_x.jpg: what the sun carries down through the dome. Run with any Python that has numpy and Pillow."""
import pathlib

import numpy as np
from PIL import Image, ImageFilter

N = 1024
rng = np.random.default_rng(39)
y, x = np.mgrid[0:N, 0:N] / N * 2 - 1
radius, angle = np.hypot(x, y), np.arctan2(y, x)
rings = np.array([0, .13, .27, .42, .57, .71, .84, .97])
band = np.clip(np.searchsorted(rings, radius) - 1, 0, len(rings) - 1)
panes = np.array([1, 12, 24, 24, 48, 48, 48, 48])[band]
turn = angle / (2 * np.pi) * panes + band * .5
cell = np.floor(turn).astype(int) % panes
glass = np.array([(255, 236, 200), (90, 170, 235), (255, 178, 84), (70, 200, 190), (180, 130, 240), (120, 200, 255), (255, 214, 140), (240, 120, 130)], float)
pick = rng.integers(0, len(glass), (len(rings), 64))
shade = rng.uniform(.65, 1.1, (len(rings), 64))
picture = glass[pick[band, cell]] * shade[band, cell][..., None]
# lead between the panes, and nothing outside the dome
lead = np.minimum(np.abs(turn - np.round(turn)) / panes * 2 * np.pi * radius, np.min(np.abs(radius[..., None] - rings[None, None, 1:]), -1))
picture *= np.clip((lead - .004) / .006, .06, 1)[..., None] * np.clip((.97 - radius) / .01, 0, 1)[..., None]
out = Image.fromarray(np.clip(picture, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(1.6))
out.save(pathlib.Path(__file__).resolve().parents[2] / "Assets/Udurgh/Shared/Textures/stained_x.jpg", quality=90)
