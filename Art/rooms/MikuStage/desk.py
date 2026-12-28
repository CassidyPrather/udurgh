"""Where everything on the mixing desk is, for the picture of its top (make_textures.py) and for the shape of it
(../MikuStage.py). Metres on the sloping panel: x from the left of whoever stands at it, y from the edge nearest them."""
import random

WIDE, DEEP = .80, .50
PITCH = .0275
STRIPS = [.030 + PITCH * (i + .5) for i in range(16)]
GROUPS = [.030 + PITCH * 16 + .014 + PITCH * (i + .5) for i in range(4)]
MASTER = .030 + PITCH * 20 + .028  # where the section on the right begins
# How far from the front each knob of a strip is, and which cap it wears.
ROWS = [(.470, "red"), (.438, "blue"), (.412, "blue"), (.386, "blue"), (.360, "blue"), (.328, "teal"), (.302, "teal"), (.276, "teal"), (.250, "teal"), (.216, "white")]
MUTE, SOLO = .190, .173
FADER = (.032, .146)  # the slot, from end to end
METERS = [(MASTER + .020 + .022 * i, .345, .010, .120) for i in range(6)]  # x, y, wide, tall: ladders of lamps

_dice = random.Random(2400)
KNOBS = [(x, y, cap, _dice.uniform(-130, 130) if cap != "blue" else _dice.gauss(0, 38), .0066) for x in STRIPS for y, cap in ROWS]
KNOBS += [(x, y, "white", _dice.uniform(-60, 60), .0066) for x in GROUPS for y in (.302, .276, .250, .216)]
KNOBS += [(MASTER + .026 + .034 * i, y, cap, _dice.uniform(-120, 60), .0085) for i in range(4) for y, cap in ((.300, "teal"), (.262, "white"), (.224, "white"))]
MUTES = {(i, MUTE): _dice.random() < .3 for i in range(20)}
_wave = [.62, .58, .66, .70, .30, .64, .52, .55, .60, .0, .0, .48, .72, .72, .40, .0, .74, .70, .66, .5]
FADERS = [(x, _wave[i]) for i, x in enumerate(STRIPS + GROUPS)] + [(MASTER + .050, .76), (MASTER + .050 + PITCH, .755)]

# The picture is a square: the panel across the top of it, and under that the rest, as (left, top, right, bottom).
SIZE = 1024
SCALE = SIZE / WIDE
PANEL = (0, 0, SIZE, int(DEEP * SCALE))
CAPS = {name: (40 + 72 * i, 980) for i, name in enumerate(("red", "blue", "teal", "white", "black"))}  # the middle of each knob's top
CAP = 26  # how many pixels its radius is
FLAT = {"cap": (420, 980), "line": (452, 980), "grey": (484, 980), "dark": (516, 980), "mute": (560, 980), "lit": (604, 980)}
UNITS = [(0, 660, 700, 720), (0, 730, 700, 790), (0, 800, 700, 920)]  # what is in the rack: 1U, 1U, 2U


def uv(px, py):
    """Of a pixel."""
    return px / SIZE, 1 - py / SIZE


def on_panel(x, y):
    return x * SCALE, PANEL[3] - y * SCALE
