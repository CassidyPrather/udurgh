"""Rita's bunker: a tunnel, a blast door that stands open, a low warm mess of a room, and a window as long as a wall. Below the window
is the garage, and in the garage is the tank.

It is in pieces, because it is large. In Bunker/: bunker_base.py has the materials and the shapes that the others use, bunker_shell.py the
concrete, the door and the window, bunker_tank.py the tank, bunker_home.py and bunker_den.py where she lives, bunker_garage.py all else down
there, and bunker_neon.py what lights it."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "Bunker"))
from bunker_base import G, V, on, r
import bunker_shell
import bunker_tank
import bunker_home
import bunker_den
import bunker_garage
import bunker_neon
from bunker_home import W

SOD, PHO, VIO = "#ff9c46", "#3dffc4", "#8a3dff"      # the street's light, the light of screens and leaves, and the sign's
BULB, COLD = "#ffae66", "#8dffe2"                    # what of those is bright enough to live by

r.spawn((0, 0, 1.3))
r.spot("bunny", on(W(4, .36), (0, .01, .42))[0], (0, 60, 0))
r.spot("probe", (-.2, 1.5, 7.2), size=[8.6, 3.0, 7.4], centre=[0, 0, 0])
r.spot("probe", (.0, .3, 19), name="probe_garage", size=[19, 6.0, 18.4], centre=[0, 0, 0], resolution=256)
r.air(ambient="#12171b", bounds=((-.4, 2.6, 19), (21, 15, 42)))

# -- light that is baked -------------------------------------------------------------------------------------------------------
r.light((.12, 2.45, 2.05), COLD, 3.0, 6, bulb=.3)
r.light((-.52, 1.72, 8.66), BULB, 2.2, 5.5, bulb=.2)
for x, z in ((-1.75, 8.10), (2.35, 8.27), (-.05, 4.83)):
    r.light((x, 2.25, z), BULB, 1.1, 5, bulb=.15)
r.light(on(W(2, 1.86), (0, 1.55, .75))[0], PHO, 2.4, 5, bulb=.5)
r.light(on(W(0, .82), (0, 1.35, .75))[0], "#52ffb4", 2.4, 5, bulb=.4)
r.light(on(W(1, 1.95), (0, 1.65, .55))[0], "#ffd7a0", 2.0, 3.6, bulb=.3)
r.light(on(W(5, 1.95), (0, 1.86, .40))[0], VIO, 3.2, 5.5, bulb=.3)
r.light(on(W(5, 1.2), (0, 1.9, .70))[0], BULB, 1.2, 4, bulb=.2)
r.light(on(W(4, 2.05), (0, 1.42, -.40))[0], BULB, .8, 3, bulb=.15)
r.light((1.34, 5.6, 6.42), COLD, 4.5, 12, kind="spot", rot=(90, 0, 0), angle=46, bulb=.3)
r.light((1.34, 7.6, 6.42), SOD, 3.0, 8, bulb=.3)
bunker_garage.lights()
bunker_neon.lights()

# -- what it sounds like ---------------------------------------------------------------------------------------------------------
r.spot("sound", on(W(0, .82), (0, 1.2, .3))[0], name="rack_hum", clip="loop_hum", volume=.10, reach=5, near=.8, pitch=1.15)
r.spot("sound", on(W(5, 1.95), (0, 1.86, .10))[0], name="sign_buzz", clip="loop_neon", volume=.08, reach=3.5, near=.5)
r.spot("sound", (1.34, 3.6, 6.42), name="shaft_patter", clip="loop_rain", volume=.14, reach=6, near=1)
r.spot("sound", (1.34, 3.9, 6.42), name="shaft_air", clip="Bunker/loop_fan", volume=.14, reach=8, near=1.2)
r.spot("sound", (-2.28, -.4, 32.0), name="street_rain", clip="loop_rain", volume=.34, reach=19, near=3)
r.spot("sound", (0, 1.5, 18), name="hall_air", clip="loop_hall", volume=.10, reach=16, near=5, pitch=.7)
r.save()
