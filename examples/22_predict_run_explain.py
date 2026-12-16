# 22 · Predict, run, explain: the 3-hour rung of the learner ladder.
#
# Four experiments, one at a time. For each: work out on paper what should happen, using the formula on the page
# (docs/learn/ladder/3_hours.md), run it, then explain the difference. The sketch writes the formula's answer, what
# physics measured, and the world's own list of what it simplifies (world.assumptions()). The explanation is often
# in that list, and sometimes it is in the formula.
#
# You are done when you have a table: predicted, measured, and why they differ.

import math

import funground as f
from funground_physics import World

EXPERIMENT = "fall"          # ← "fall", "pendulum", "ramp" or "bounce"

DROP = 3.0                   # fall, bounce: metres above the floor the ball starts from
LENGTH = 2.0                 # pendulum: metres from the pivot to the middle of the ball
ANGLE = 10                   # pendulum: degrees from straight down it starts at
SLOPE = 30                   # ramp: degrees
BLOCK_FRICTION = 0.2         # ramp: the block's friction (the ramp keeps funground's default)
BOUNCE = 0.6                 # bounce: how much speed the ball keeps (the floor keeps funground's default)

G = 9.8                      # gravity, metres a second squared
SCALE = 50                   # pixels in a metre
BALL = 20                    # the ball's size, pixels across

world = World(gravity=G, scale=SCALE)
FLOOR = 0                    # the floor's top, pixels from the top of the window (set in setup)
thing = None                 # the ball or block the experiment watches
predicted = measured = None  # the formula's answer and physics' answer, in the units below
UNITS = {"fall": "s", "pendulum": "s", "ramp": "m/s²", "bounce": "m"}
QUESTIONS = {"fall": "how long it takes to reach the floor", "pendulum": "how long one swing there and back takes",
             "ramp": "how quickly the block speeds up", "bounce": "how high it comes back up"}
notes: dict = {}             # what each experiment keeps between frames


def setup():
    global thing, FLOOR, predicted
    f.size(480, 520)
    world.walls(f.width, f.height, thickness=20)
    FLOOR = f.height - 20
    if EXPERIMENT in ("fall", "bounce"):
        thing = world.ball(f.width / 2, FLOOR - BALL / 2 - DROP * SCALE, BALL, bounce=BOUNCE)
        predicted = math.sqrt(2 * DROP / G) if EXPERIMENT == "fall" else BOUNCE ** 2 * DROP
    elif EXPERIMENT == "pendulum":
        pivot = (f.width / 2, 150)
        a = math.radians(ANGLE)
        x, y = pivot[0] + LENGTH * SCALE * math.sin(a), pivot[1] + LENGTH * SCALE * math.cos(a)
        thing = world.ball(x, y, BALL)
        world.rod(thing, None, x, y, *pivot)
        notes.update(pivot=pivot, crossings=[], before=x)
        predicted = 2 * math.pi * math.sqrt(LENGTH / G)
    elif EXPERIMENT == "ramp":
        s, c = math.sin(math.radians(SLOPE)), math.cos(math.radians(SLOPE))
        middle = (f.width / 2, 260)
        world.box(*middle, 640, 16, fixed=True, angle=SLOPE)                  # friction: funground's default
        along = -260                                                         # from the ramp's middle, uphill
        x, y = middle[0] + along * c + s * 18, middle[1] + along * s - c * 18  # just above its surface
        thing = world.box(x, y, 20, 20, friction=BLOCK_FRICTION, angle=SLOPE)
        predicted = G * (s - BLOCK_FRICTION * c)
    else:
        raise ValueError(f'EXPERIMENT is {EXPERIMENT!r}: use "fall", "pendulum", "ramp" or "bounce"')


def speed_m() -> float:
    return thing.speed / SCALE


def measure() -> None:
    """Called after each update: sets `measured` once the experiment has its answer."""
    global measured
    if measured is not None:
        return
    if EXPERIMENT == "fall":
        if thing.y + BALL / 2 >= FLOOR:                       # its bottom has reached the floor's top
            measured = world.time                             # to the nearest step
    elif EXPERIMENT == "pendulum":
        pivot_x, crossings = notes["pivot"][0], notes["crossings"]
        if notes["before"] < pivot_x <= thing.x:              # passing under the pivot, going right
            crossings.append(world.time)
        notes["before"] = thing.x
        if len(crossings) == 3:                               # two whole swings: take the average
            measured = (crossings[-1] - crossings[0]) / 2
    elif EXPERIMENT == "ramp":
        if "start" not in notes and world.time >= 0.5:        # once it is sliding, time 1 second of it
            notes["start"] = (world.time, speed_m())
        elif "start" in notes and world.time >= notes["start"][0] + 1:
            t0, v0 = notes["start"]
            measured = (speed_m() - v0) / (world.time - t0)
    else:
        vy = thing.velocity[1]                                # negative is up on screen
        if vy < -1:
            notes["top"] = min(notes.get("top", thing.y), thing.y)
        elif "top" in notes and vy >= 0:                      # the top of its first hop
            measured = (FLOOR - BALL / 2 - notes["top"]) / SCALE


def draw():
    f.background("ivory")
    world.update()
    measure()
    world.draw()
    if EXPERIMENT == "pendulum":
        f.stroke("gray")
        f.line(*notes["pivot"], thing.x, thing.y)
    f.no_stroke()
    f.fill("black")
    f.text_size(14)
    unit = UNITS[EXPERIMENT]
    f.text(f"{EXPERIMENT}: {QUESTIONS[EXPERIMENT]}", 30, 44)
    f.text(f"the formula says  {predicted:.3f} {unit}", 30, 66)
    f.text(f"physics measured  {'…' if measured is None else f'{measured:.3f} {unit}'}", 30, 86)
    if measured is not None:
        f.text(f"difference  {measured - predicted:+.3f} {unit}", 30, 106)
        f.fill("dimgray")
        f.text("press a: what the world simplifies", 30, FLOOR - 16)


def key_pressed():
    if f.key == "a":                                          # a: print what the world simplifies
        print(*world.assumptions(), sep="\n")


f.run()
