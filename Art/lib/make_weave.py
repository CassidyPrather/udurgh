"""Shared/Textures/weave_c.png and weave_n.png: rows of knotted yarn in rose, blush, wine and gold. Tiles."""
import math
import pathlib
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

N, K = 1024, 2
S = N * K
rng = random.Random(5)
ROWS = 32
bands = ["#d9849c", "#d9849c", "#cf6f8d", "#e3a5b4", "#e3a5b4", "#e9bcc4", "#b4506f", "#8a3355", "#d9849c", "#c9a45e", "#d9849c", "#e3a5b4", "#cf6f8d", "#b4506f", "#6a3f66", "#cf6f8d"]
colour = Image.new("RGB", (S, S), "#7c3550")
height = Image.new("L", (S, S), 40)
dc, dh = ImageDraw.Draw(colour), ImageDraw.Draw(height)
rh = S / ROWS
cols = 40
cw = S / cols
wave = lambda x, r: math.sin(x / S * 2 * math.pi * 2 + r * 0.4) * rh * 0.55
for r in range(-1, ROWS + 1):
    base = bands[(r % ROWS) // 2 % len(bands)]
    c0 = np.array([int(base[i:i + 2], 16) for i in (1, 3, 5)], float)
    for c in range(cols + 1):
        cell = random.Random((r % ROWS) * 100 + c % cols)
        k = cell.uniform(0.86, 1.1)
        fill = tuple(int(min(255, v * k)) for v in c0)
        x, y = (c + 0.5 * (r % 2)) * cw, (r + 0.5) * rh + wave((c + .5 * (r % 2)) * cw, r % ROWS)
        slant = 0.28 * rh * (1 if (r % ROWS) % 2 else -1)
        for t, (sc, light) in enumerate(((1.0, 0.72), (0.8, 1.0), (0.45, 1.13))):
            w, h = cw * 0.56 * sc, rh * 0.52 * sc
            pts = [(x + w * math.cos(a), y + h * math.sin(a) + slant * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 18)]
            for ox in (-S, 0, S):
                q = [(px + ox, py) for px, py in pts]
                dc.polygon(q, fill=tuple(int(min(255, v * light)) for v in fill))
                dh.polygon(q, fill=(95, 165, 220)[t])
out = pathlib.Path(__file__).resolve().parents[2] / "Assets/Udurgh/Shared/Textures"
colour = colour.filter(ImageFilter.GaussianBlur(1.6)).resize((N, N), Image.LANCZOS)
colour.save(out / "weave_c.jpg", quality=88)
h = np.asarray(height.filter(ImageFilter.GaussianBlur(3)).resize((N, N), Image.LANCZOS), float) / 255
dx, dy = np.roll(h, -1, 1) - np.roll(h, 1, 1), np.roll(h, -1, 0) - np.roll(h, 1, 0)
n = np.dstack([-dx * 5, dy * 5, np.ones_like(h)])
n /= np.linalg.norm(n, axis=2, keepdims=True)
Image.fromarray(((n * 0.5 + 0.5) * 255).astype("uint8")).save(out / "weave_n.jpg", quality=90)
