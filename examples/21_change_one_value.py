# 21 · Change one value: the 30-minute rung of the learner ladder.
#
# A ball falls from 3 metres and bounces. Each time it comes back up, the sketch writes how high it got. Run it,
# read the heights, then change BOUNCE below (try 0.9, then 0.3), run it again and compare. That one number
# decides how much of its speed the ball keeps when it hits the floor: 1 keeps it all, 0 none.
#
# You are done when you can show two runs side by side and say which value made the difference.

import funground as f
from funground_physics import World

BOUNCE = 0.6                 # ← the one value to change: 0 (a lump of clay) to 1 (a perfect bouncer)
DROP = 3.0                   # metres above the floor it starts from
SCALE = 50                   # pixels in a metre

world = World(scale=SCALE)
FLOOR = 0                    # the floor's top, in pixels from the top of the window (set in setup)
ball = None
heights: list[float] = []    # how high it came back up after each bounce, in metres
lowest = None                # the highest point of the current hop (the smallest y on screen)
rising = False


def setup():
    global ball, FLOOR
    f.size(360, 500)
    world.walls(f.width, f.height, thickness=20)          # a floor, two sides and a lid, each 20 pixels thick
    FLOOR = f.height - 20
    ball = world.ball(f.width / 2, FLOOR - 20 - DROP * SCALE, 40, bounce=BOUNCE)


def height_of(y: float) -> float:
    """How high the bottom of the ball is above the floor, in metres."""
    return (FLOOR - 20 - y) / SCALE


def watch() -> None:
    """Note the top of each hop: where the ball stops rising and starts to fall again."""
    global lowest, rising
    vy = ball.velocity[1]                                 # pixels a second; negative is up on screen
    if vy < -1:
        rising = True
        lowest = ball.y if lowest is None else min(lowest, ball.y)
    elif rising and vy >= 0:
        rising = False
        if lowest is not None and height_of(lowest) > 0.01:
            heights.append(height_of(lowest))
        lowest = None


def draw():
    f.background("ivory")
    world.update()
    watch()
    world.draw()
    f.fill("black")
    f.text_size(15)
    f.text(f"BOUNCE = {BOUNCE}", 14, 24)
    f.text(f"dropped from {DROP:.1f} m", 14, 44)
    for i, h in enumerate(heights[:6]):
        f.text(f"bounce {i + 1}: back up to {h:.2f} m", 14, 74 + 20 * i)


f.run()
