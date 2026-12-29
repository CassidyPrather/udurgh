"""Which board of the shack is where. make_cabin.py paints them and camp.py hangs them, and both have to agree.

Metres. A wall is as long as it is, and s goes along it. The two sides are one picture: seen in a mirror, one is the other."""
import random

SIZE = 2048
LOW, HIGH, ROWS = .13, 2.76, 19
ROW = (HIGH - LOW) / ROWS
LAP = .012  # so much of a board hangs over the one below
STUD = .60  # they are nailed at each of these
LONG = dict(side=5.99, front=3.50)
WINDOW = (1.37, 2.32, .78, 2.24)  # in the side: from, to, lowest, highest
DOOR = (.60, 1.72, 0, 2.27)  # in the front
LEAF = (.67, 1.65, .15, 2.21)  # the door's own boards: from, to, foot, head
PLANKS = 7
PX = SIZE / LONG["side"]
TALL = round((HIGH - LOW + LAP) * PX)
# Where in the picture each thing is: left, top, how wide, how high, in dots.
PLACE = dict(side=(0, 0, SIZE, TALL), front=(0, TALL, round(LONG["front"] * PX), TALL), door=(1212, TALL, 420, TALL))
POSTS, POST_WIDE, POST_HIGH = 7, .150, 2.80
POST_AT = (1644, TALL, 56, TALL)  # the first of them; each is as wide again further on


def boards(name):
    """(row, from, to, how much its two ends have sagged) for each board of a wall, as if nothing were cut out of it."""
    rng, out, last = random.Random("shack " + name), [], ()
    for j in range(ROWS):
        long, cuts = LONG[name], []
        shut = WINDOW if name == "side" else DOOR
        for k in range(3 if long > 4 else 1 + rng.randrange(2)):
            # Not where a sliver of a board would be left beside the window or the door.
            free = [n for n in range(2, int((long - .45) / STUD) + 1) if all(abs(n - m) > 1 for m in (*cuts, *last))
                    and all(abs(n * STUD - q) > .2 for q in shut[:2])]
            if free:
                cuts.append(rng.choice(free))
        last = tuple(cuts)
        ends = [0, *sorted(n * STUD for n in cuts), long]
        for a, b in zip(ends, ends[1:]):
            out.append((j, a, b, rng.uniform(-.005, .004), rng.uniform(-.005, .004)))
    return out


def on(name, s, y):
    """Where in the picture a place on a wall or on the door is."""
    if name == "door":
        s, y, long, high = s - LEAF[0], y - LEAF[2], LEAF[1] - LEAF[0], LEAF[3] - LEAF[2]
    else:
        y, long, high = y - LOW + LAP, LONG[name], HIGH - LOW + LAP
    left, top, wide, tall = PLACE[name]
    s, y = min(1, max(0, s / long)), min(1, max(0, y / high))
    return (left + 1 + s * (wide - 2)) / SIZE, 1 - (top + tall - 1 - y * (tall - 2)) / SIZE


def on_post(n, x, y):
    """The same for post n: x from -.5 to .5 across it, and y up from the ground."""
    left, top, wide, tall = POST_AT
    return (left + (n % POSTS) * wide + 4 + (x + .5) * (wide - 8)) / SIZE, 1 - (top + tall - 2 - min(1, max(0, y / POST_HIGH)) * (tall - 4)) / SIZE
