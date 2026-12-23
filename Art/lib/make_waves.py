"""Shared/Textures/waves_n.png: a tiling normal map of small waves."""
import pathlib
import numpy as np
from PIL import Image

N = 512
y, x = np.mgrid[0:N, 0:N] / N * 2 * np.pi
rng = np.random.default_rng(4)
h = np.zeros((N, N))
for _ in range(60):
    a, b = rng.integers(-9, 10, 2)
    k = np.hypot(a, b)
    if k > 0.5:
        h += np.cos(a * x + b * y + rng.uniform(0, 7)) / k ** 1.3
h /= h.std()
dx, dy = np.roll(h, -1, 1) - np.roll(h, 1, 1), np.roll(h, -1, 0) - np.roll(h, 1, 0)
n = np.dstack([-dx * 3, dy * 3, np.ones_like(h)])
n /= np.linalg.norm(n, axis=2, keepdims=True)
out = pathlib.Path(__file__).resolve().parents[2] / "Assets/Udurgh/Shared/Textures/waves_n.png"
Image.fromarray(((n * 0.5 + 0.5) * 255).astype("uint8")).save(out)
