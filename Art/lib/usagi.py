"""The rabbits, and the stars they like."""
import math

from kit import place
import bpy  # makes mathutils importable where bpy is a module
from mathutils import Vector


def star(p, at, rot, rad, mat, thick=.12, puffy=.5, **kw):
    """A fat five-pointed star facing +z."""
    m = place(at, rot)
    ring = [(math.sin(k * math.pi / 5) * rad * (1 if k % 2 == 0 else puffy), math.cos(k * math.pi / 5) * rad * (1 if k % 2 == 0 else puffy)) for k in range(10)]
    for s in (-1, 1):
        def point(u, v, s=s):
            i, f = int(u * 20) // 2, (int(u * 20) % 2) / 2
            a, b = ring[i % 10], ring[(i + 1) % 10]
            x, y = a[0] * (1 - f) + b[0] * f, a[1] * (1 - f) + b[1] * f
            return tuple(m @ Vector((x * v * -s, y * v, s * thick / 2 * math.sqrt(max(0, 1 - v ** 2.4)))))
        p.sheet(point, 20, 5, mat, **kw)


def bunny(p, at, yaw, s, body, inner="ceri_pink", tilt=0, plush="plush", seg=14):
    """A small rabbit. There is one of these in most rooms if you look."""
    m = place(at, (tilt, yaw, 0), s)
    q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
    k = dict(colour=body)
    e = lambda c, rad, sc, rot=(0, 0, 0), mat=plush, **kk: p.ball(rad * s, q(*c), mat, sc, seg, (rot[0] + tilt, rot[1] + yaw, rot[2]), **kk)
    e((0, .30, 0), .30, (1, .98, .92), **k)
    e((0, .74, .04), .25, (1.05, .92, .95), **k)
    for x in (-1, 1):
        e((x * .11, 1.16, -.02), .075, (1, 3.3, .7), (-6, 0, x * -9), **k)
        e((x * .112, 1.16, .025), .045, (1, 3.7, .7), (-6, 0, x * -9), inner)
        e((x * .17, .08, .20), .10, (1, .7, 1.6), **k)
        e((x * .23, .40, .17), .08, (.9, 1.5, .9), (30, 0, x * 20), **k)
        e((x * .095, .78, .262), .027, (1, 1.2, .5), mat="ink")
        e((x * .155, .70, .225), .036, (1, .7, .4), mat=inner)
    e((0, .715, .282), .02, (1.2, .8, .7), mat=inner)
    e((0, .24, -.27), .09, (1, 1, 1), colour="#ffffff")
