"""Draws the skins of this coast's trees, all in one picture: four columns, each of which goes round a trunk once and joins itself.
From the left: coast banksia, coast tea-tree, the foot of a manna gum (rough below, bare above), and what a grass tree or a tree
fern stands on, which is the ends of its old leaves.

    uv run --no-project --with numpy --with pillow Art/rooms/BigWalk/make_barks.py

A column is 480 dots round and 2048 up, with 16 on either side that say again what is at the other side of it."""
import pathlib

import numpy as np
from PIL import Image

OUT = pathlib.Path(__file__).resolve().parents[3] / "Assets/Udurgh/Rooms/BigWalk/Textures"
W, H, EDGE = 480, 2048, 16
dice = np.random.default_rng(12)
Y, X = np.mgrid[0:H, 0:W].astype(float)                            # y goes up the tree
rgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def smooth(x, a=0.0, b=1.0):
    k = np.clip((x - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


def lay(under, over, how):
    over = rgb(over) if isinstance(over, str) else over
    return under * (1 - how[..., None]) + over * how[..., None]


def noise(nx, ny, x=None, y=None):
    """From -1 to 1, nx lumps round and ny up, and no seam either way."""
    x, y = X if x is None else x, Y if y is None else y
    g = dice.uniform(-1, 1, (ny, nx))
    u, v = x / W * nx, y / H * ny
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = u - i, v - j
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    q = lambda di, dj: g[(j + dj) % ny, (i + di) % nx]
    return (q(0, 0) * (1 - a) + q(1, 0) * a) * (1 - b) + (q(0, 1) * (1 - a) + q(1, 1) * a) * b


def cloud(nx, ny, times=4, x=None, y=None):
    return sum(noise(nx * 2 ** k, ny * 2 ** k, x, y) * .55 ** k for k in range(times)) / 1.6


def cells(nx, ny, x, y, loose=.8, wide=1.0):
    """Which piece each dot is in (a number for each from 0 to 1, and how far it is from the piece's middle), and how far from the crack."""
    px, py, luck = dice.uniform(.5 - loose / 2, .5 + loose / 2, (ny, nx)), dice.uniform(.5 - loose / 2, .5 + loose / 2, (ny, nx)), dice.random((ny, nx))
    u, v = x / W * nx, y / H * ny
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    first, second = np.full(x.shape, 9.0), np.full(x.shape, 9.0)
    mine, dx, dy = np.zeros(x.shape), np.zeros(x.shape), np.zeros(x.shape)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            a, b = (j + dj) % ny, (i + di) % nx
            ox, oy = u - (i + di + px[a, b]), v - (j + dj + py[a, b])
            d = np.hypot(ox * wide, oy)
            near = d < first
            second = np.where(near, first, np.minimum(second, d))
            for keep, new in ((mine, luck[a, b]), (dx, ox), (dy, oy)):
                keep[near] = new[near]
            first = np.where(near, d, first)
    ragged = 1 + .9 * noise(60, 256) + .7 * noise(120, 512)                 # no crack is as wide as another, nor as straight
    return mine, dx, dy, (second - first) * np.clip(ragged, .3, 3) + .10 * smooth(noise(26, 90), .0, .7)


def banksia():
    """Grey, hard and rough all over with short lumps, no bigger than a thumb's end, in rows that nearly run up; rust in the cracks, and lichen."""
    wx, wy = X + 9 * noise(9, 40) + 6 * noise(30, 130) + 3 * noise(80, 340), Y + 10 * noise(9, 40) + 8 * noise(30, 130) + 4 * noise(80, 340)
    luck, _, dy, gap = cells(34, 66, wx, wy, .95, 1.1)
    big, _, _, split = cells(12, 11, X + 22 * cloud(9, 40, 4), Y + 24 * cloud(7, 24, 3), .95, 1.0)
    lump = smooth(gap, .02, .42) * (.45 + .55 * luck) * (.82 + .30 * noise(90, 380))
    crack = (1 - smooth(split, .0, .12)) * smooth(noise(14, 40), -.35, .35)
    high = 5.2 * lump - 4.0 * crack + 1.1 * cloud(60, 250, 3) + 2.0 * cloud(8, 24, 3)
    c = lay(np.ones((H, W, 3)) * rgb("#8b8378"), "#a9a297", smooth(luck, .35, 1))
    c = lay(c, "#716759", smooth(-cloud(6, 20, 4), .02, .45))
    c = lay(c, "#6f5a48", .55 * (1 - smooth(gap, .02, .30)))
    c = lay(c, "#3a2c22", np.clip(.80 * (1 - smooth(gap, .0, .10)) + .85 * crack, 0, .92))
    c = lay(c, "#b9b2a6", .38 * smooth(lump, .62, .95))
    rows = np.exp(-((Y / H * 26 + .35 * noise(6, 40)) % 1 - .5) ** 2 / .004) * smooth(noise(16, 60), .15, .6)      # it breathes through these
    c, high = lay(c, "#5b4837", .5 * rows), high + 2.2 * rows
    spots = cloud(7, 30, 5) + .25 * noise(60, 250)
    for tone, at, much in (("#b3b9a8", .36, .62), ("#8f9d88", .56, .5)):
        c = lay(c, tone, much * smooth(spots, at, at + .07) * (.45 + .55 * smooth(lump, .1, .5)))
    return c * (1 + .10 * noise(120, 510))[..., None], high


def tea_tree():
    """Ropes that wind up it, and over them thin grey bark, split lengthwise, that lifts at one side and comes away in strips. Red-brown under."""
    lean = X + Y / H * W                                          # once round, all the way up
    x = lean + 26 * cloud(3, 9, 3)
    rope = np.abs(noise(7, 6, x + 9 * noise(12, 26), Y))
    luck, dx, dy, gap = cells(23, 11, x + 6 * noise(24, 60) + 3 * noise(70, 200), Y + 60 * noise(23, 9), .95, 1.0)
    fibre = noise(70, 26, x + 3 * noise(30, 90), Y) * .6 + noise(150, 44, x, Y) * .4
    lift = smooth(dx, -.45, .45)
    gone = smooth(luck + .10 * noise(40, 60), .84, .90) * smooth(gap, .0, .06)
    split = 1 - smooth(gap, .0, .075)
    high = 9 * smooth(rope, .0, .5) + 3.0 * lift * (1 - gone) + 1.7 * fibre - 3.2 * split - 2.2 * gone
    c = lay(np.ones((H, W, 3)) * rgb("#948b80"), "#b5ada1", smooth(luck, .1, .7))
    c = lay(c, "#7a7065", smooth(-cloud(5, 12, 4), .0, .4) * .8)
    c = lay(c, "#8d6b54", .75 * gone)
    c = lay(c, "#5a493c", .55 * smooth(-fibre, .10, .6))
    c = lay(c, "#c9c2b6", .55 * smooth(lift, .72, 1) * (1 - gone))
    c = lay(c, "#352921", .85 * split * smooth(noise(20, 40), -.7, .2))
    c = lay(c, "#4a3d33", .70 * (1 - smooth(rope, .0, .16)))
    c = lay(c, "#a9b39c", .40 * smooth(cloud(9, 34, 4), .46, .56))
    return c * (1 + .07 * noise(160, 300))[..., None], high


def gum():
    """The whole of a trunk, from the sand to where it parts: old bark, stringy and grey-brown, as high as a chest, that tears off upward; and bare above."""
    up = Y / H
    way = X + 10 * noise(5, 12)
    bare = np.ones((H, W, 3)) * rgb("#e6dfce")
    streak = cloud(8, 7, 4, way, Y)
    bare = lay(bare, "#c3c2bb", .85 * smooth(streak, .10, .26))
    bare = lay(bare, "#a7a7a2", .7 * smooth(cloud(9, 9, 4, way, Y), .28, .40))
    bare = lay(bare, "#dcbd9c", .75 * smooth(cloud(7, 6, 4, way, Y), .18, .34))
    bare = lay(bare, "#c99f78", .6 * smooth(cloud(12, 8, 3, way, Y), .36, .46))
    luck, dx, dy, _ = cells(26, 60, X + 6 * noise(20, 60), Y + 8 * noise(20, 60), .95)
    dots = smooth(luck, .72, .76) * (1 - smooth(np.hypot(dx * 1.7, dy * .75), .07, .15))                   # scars, short and dark, all over it
    bare = lay(bare, "#6d5140", .85 * dots)
    high = 1.0 * cloud(20, 60, 3) - 2.0 * dots + 1.2 * smooth(streak, .10, .26)
    tongue = np.abs(noise(11, 1)) ** 2 * .30 + np.abs(noise(23, 1)) * .07
    edge = .235 + .05 * noise(4, 1) + tongue + .010 * noise(60, 60)
    old = 1 - smooth(up - edge, -.002, .003)
    under = np.exp(-np.clip(up - edge, 0, 1) / .010) * (1 - old)
    x = X + 9 * cloud(6, 24, 3)
    cord = noise(38, 26, x, Y) * .6 + noise(84, 60, x, Y) * .4
    luck, dx, _, gap = cells(31, 13, x + 5 * noise(30, 90) + 2.5 * noise(90, 200), Y + 60 * noise(31, 9), .95)
    rough = lay(np.ones((H, W, 3)) * rgb("#81705f"), "#9d8f7e", smooth(luck, .3, .9))
    rough = lay(rough, "#5f4c3d", .8 * smooth(-cord, .0, .5))
    rough = lay(rough, "#33261d", .85 * (1 - smooth(gap, .0, .10)))
    rough = lay(rough, "#b7a48c", .8 * smooth(up - edge, -.030, -.004) * smooth(cord, -.2, .4))
    c = lay(lay(bare, "#8d7763", .65 * under), rough, old)
    high = high * (1 - old) + old * (7 + 3.4 * cord + 3.5 * smooth(gap, .0, .16) + 1.5 * smooth(dx, -.4, .4))
    return c * (1 + .05 * noise(160, 640))[..., None], high


def stubs():
    """The ends of old leaves, packed like scales, each a little out over the one below; and most of them have been through a fire."""
    ny, nx = 150, 30
    v = Y / H * ny + .55 * noise(9, 60) + .45 * noise(40, 200)
    j = np.floor(v)
    u = X / W * nx + .5 * (j % 2) + .30 * noise(14, 80) + .22 * noise(60, 300)
    i = np.floor(u)
    a, b = u - i - .5, v - j
    luck = dice.random((ny + 2, nx + 2))[(j.astype(int)) % ny, i.astype(int) % nx]
    tip = .30 + .68 * np.clip(1 - np.abs(2 * a) ** 1.5, 0, 1) * (.45 + .55 * luck)
    on = smooth(tip - b, -.02, .06)
    high = on * (2 + 5.5 * b * (.6 + .4 * luck)) - 2.5 * smooth(np.abs(a), .38, .5) + .8 * noise(120, 260)
    c = lay(np.ones((H, W, 3)) * rgb("#4a3f36"), "#6b5a49", smooth(luck, .45, 1))
    c = lay(c, "#241d18", .75 * smooth(cloud(6, 14, 4), -.12, .25))
    c = lay(c, "#8b7a65", .50 * smooth(b, .35, .75) * on * smooth(luck, .2, .7))
    c = lay(c, "#17120e", .88 * (1 - on))
    c = lay(c, "#2b231c", .5 * smooth(np.abs(a), .36, .5))
    return c * (1 + .12 * noise(160, 640))[..., None], high


colour, bump = [], []
for draw, deep in ((banksia, .30), (tea_tree, .26), (gum, .26), (stubs, .30)):
    c, high = draw()
    dx, dy = (np.roll(high, 1, 1) - np.roll(high, -1, 1)) * deep, (np.roll(high, 1, 0) - np.roll(high, -1, 0)) * deep
    n = np.dstack([dx, dy, np.ones_like(dx)])
    n = n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5
    colour.append(np.pad(np.clip(c, 0, 1), ((0, 0), (EDGE, EDGE), (0, 0)), "wrap")[::-1])
    bump.append(np.pad(n, ((0, 0), (EDGE, EDGE), (0, 0)), "wrap")[::-1])
save = lambda name, a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(OUT / name, quality=91, subsampling=0)
save("barks_big.jpg", np.concatenate(colour, 1))
save("barks_big_n.jpg", np.concatenate(bump, 1))
print("[barks] done")
