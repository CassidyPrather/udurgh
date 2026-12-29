"""ash_c and ash_n: what is left of a fire, close up: flakes that still have the shape of what they were, powder between them, specks of
charcoal. Nearly without a colour of its own, since furniture.ash gives it one at every corner. scorch_c: what it burnt into the floor round it, which goes
from soot to nothing.

    uv run --no-project --with numpy --with pillow python Art/lib/make_ash.py
"""
import pathlib

import numpy as np
from PIL import Image, ImageDraw

OUT = pathlib.Path(__file__).resolve().parents[2] / "Assets/Udurgh/Shared/Textures"
N = 512
rng = np.random.default_rng(11)


def cloud(power, low=1):
    """Noise that repeats at its edges, from -1 to 1."""
    f = np.hypot(np.fft.fftfreq(N)[:, None], np.fft.fftfreq(N)[None]) * N
    k = np.where(f >= low, np.maximum(f, 1) ** -power, 0)
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * k).real
    return a / np.abs(a).max()


height = .5 + .20 * cloud(1.6, 2) + .10 * cloud(.7, 20)
tone = .60 + .16 * cloud(1.5, 2) + .10 * cloud(.5, 30)
for many, big, lift, light in ((300, 24, .10, (.52, .72)), (1100, 11, .07, (.48, .80)), (2600, 4.5, .05, (.36, .95))):
    for _ in range(many):
        x, y, a, long = rng.uniform(0, N), rng.uniform(0, N), rng.uniform(0, 2 * np.pi), big * rng.uniform(.4, 1)
        n = rng.integers(5, 9)
        turn = np.sort(rng.uniform(0, 2 * np.pi, n))
        far = rng.uniform(.55, 1, n)
        px, py = np.cos(turn) * far * long, np.sin(turn) * far * long * rng.uniform(.3, .8)
        qx, qy = px * np.cos(a) - py * np.sin(a), px * np.sin(a) + py * np.cos(a)
        r = int(long) + 2
        one = Image.new("L", (2 * r * 4, 2 * r * 4))
        ImageDraw.Draw(one).polygon([((u + r) * 4, (v + r) * 4) for u, v in zip(qx, qy)], fill=255)
        m = np.asarray(one.resize((2 * r, 2 * r), Image.LANCZOS)) / 255
        iy, ix = (np.arange(2 * r) + int(y) - r) % N, (np.arange(2 * r) + int(x) - r) % N
        at = np.ix_(iy, ix)
        slope = (np.arange(2 * r) - r)[None] / r * rng.uniform(-.05, .05) + (np.arange(2 * r) - r)[:, None] / r * rng.uniform(-.05, .05)
        height[at] += m * (height[int(y) % N, int(x) % N] * .5 - height[at] * .5 + lift + slope)
        tone[at] += m * (rng.uniform(*light) * (.92 + .5 * (height[at] - .5)) - tone[at]) * .85
for _ in range(340):  # charcoal
    x, y, r = rng.integers(0, N), rng.integers(0, N), rng.uniform(.8, 2.4)
    k = np.arange(-4, 5)
    m = np.clip(r - np.hypot(k[None] * rng.uniform(.7, 1.3), k[:, None]), 0, 1)
    at = np.ix_((k + y) % N, (k + x) % N)
    tone[at] = tone[at] * (1 - m) + .10 * m
    height[at] += m * .05
tone = np.clip(tone, 0, 1)
warm = np.stack([tone, tone * .985, tone * .96], -1)
Image.fromarray((warm * 255 + .5).astype(np.uint8)).save(OUT / "ash_c.jpg", quality=88)
dx, dy = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 9, (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 9
n = np.stack([-dx, dy, np.ones_like(dx)], -1)
n /= np.linalg.norm(n, axis=-1, keepdims=True)
Image.fromarray(((n * .5 + .5) * 255 + .5).astype(np.uint8)).save(OUT / "ash_n.jpg", quality=90)

y, x = np.mgrid[0:N, 0:N] / (N - 1) * 2 - 1
far, a = np.hypot(x, y), np.arctan2(y, x)
tongues = sum(s * np.sin(a * k + p + 1.6 * np.sin(far * 5 + p)) for k, s, p in ((2, .07, .4), (3, .06, 2.1), (5, .045, 4.0), (9, .03, 1.2), (14, .02, 3.3)))
wisps = .16 * cloud(1.3, 3) + .10 * cloud(.8, 14)
d = far + tongues * np.clip(far * 1.6, 0, 1) + wisps
soot = np.clip((.97 - d) / .40, 0, 1)
soot = soot * soot * (3 - 2 * soot) * np.clip((1 - far) / .22, 0, 1)
soot *= 1 - .35 * np.clip(cloud(.6, 24) * 2.2, 0, 1) * (1 - soot)
deep = np.clip(soot * 1.25, 0, 1)[..., None]
brown, black = np.array([.20, .115, .06]), np.array([.045, .036, .032])
rgb = brown ** 2 * (1 - deep) + black ** 2 * deep
# The heap ends about half way out. Its dust lies on the soot from there, less and less.
dust = np.clip((.66 - far - .7 * tongues + .30 * cloud(1.0, 8) + .28 * cloud(.4, 30)) / .16, 0, 1)[..., None]
grey = (np.array([.235, .220, .205]) * (1 + .35 * cloud(.7, 12)[..., None])) ** 2
rgb = np.sqrt(rgb * (1 - dust) + grey * dust)
Image.fromarray((np.dstack([rgb, soot * .97]) * 255 + .5).astype(np.uint8)).save(OUT / "scorch_c.png", optimize=True)
