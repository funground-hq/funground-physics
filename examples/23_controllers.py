# 23 · Controllers: on-off, proportional and PID, side by side, with their errors plotted.
#
# Three blocks slide up and down on rails. Each has an engine that pushes it up, and a controller that decides
# how hard, to hold it 2 m above the floor. Gravity pulls them all down the same way.
#
#   on-off        full push below the target, none above it: it never settles, it swings round the target
#   proportional  push = KP × error: it settles, but short of the target, because it needs an error to push at all
#   PID           adds up the error over time (I) and brakes on the way in (D): it settles on the target
#
# The chart below plots each one's error (target - height) at every physics step. Change KP or PID_GAINS and
# run it again: can you predict the proportional block's error before it settles? (Hint: gravity ÷ KP.)

import funground as f
from funground_physics import World
from funground_physics.control import PID, OnOff, Proportional

TARGET = 2.0                 # metres above the floor
KP = 20.0                    # the proportional block's gain
PID_GAINS = dict(kp=30.0, ki=20.0, kd=10.0)
PUSH = 40.0                  # the strongest push, metres a second squared (gravity is 9.8)
DRAG = 2.0                   # air drag on each block: without any, a proportional push bounces for ever
SCALE = 50                   # pixels in a metre
FLOOR = 290                  # the floor's top, pixels from the top of the window
SECONDS = 8                  # how much of the past the chart shows

world = World(scale=SCALE)
blocks = []                  # (name, colour, body, controller)


def height(body) -> float:
    return (FLOOR - 10 - body.y) / SCALE


def control() -> None:
    """Before every physics step: each controller measures its block, and its engine pushes for that step."""
    for _, _, body, controller in blocks:
        body.thrust(0, -controller(height(body), world.step_size) * SCALE)


def setup():
    f.size(600, 520)
    world.walls(f.width, FLOOR + 20, thickness=20)
    for i, (name, colour, controller) in enumerate([
            ("on-off", "tomato", OnOff(TARGET, on=20.0, off=0.0, band=0.1)),
            ("proportional", "goldenrod", Proportional(TARGET, kp=KP, limits=(0, PUSH))),
            ("PID", "seagreen", PID(TARGET, limits=(0, PUSH), **PID_GAINS))]):
        x = 120 + i * 180
        body = world.box(x, FLOOR - 10, 40, 20)
        body.fill, body.drag = colour, DRAG
        world.slider(body, None, x, FLOOR - 10, direction=90)          # a rail: up and down only
        blocks.append((name, colour, body, controller))
    world.on_step = control


def draw_chart(top: float, bottom: float) -> None:
    left, right = 50, f.width - 20
    middle = (top + bottom) / 2
    per_metre = (bottom - top) / 2 / TARGET                              # the chart spans ± the target
    f.stroke("silver")
    f.line(left, middle, right, middle)                                  # error 0: on the target
    f.no_stroke()
    f.fill("gray")
    f.text_size(11)
    f.text(f"+{TARGET:g} m", 8, top + 4)
    f.text("0", 30, middle + 4)
    f.text(f"-{TARGET:g} m", 10, bottom)
    f.text(f"error (target - height), the last {SECONDS} s", left, bottom + 16)
    steps = int(SECONDS / world.step_size)
    for name, colour, _, controller in blocks:
        record = controller.record[-steps:]
        f.stroke(colour)
        f.stroke_width(2)
        for a, b in zip(record, record[1:]):
            xa = left + (a.step - record[0].step) / steps * (right - left)
            xb = left + (b.step - record[0].step) / steps * (right - left)
            f.line(xa, middle - a.error * per_metre, xb, middle - b.error * per_metre)
    f.stroke_width(1)


def draw():
    f.background("ivory")
    world.update()
    world.draw()
    y = FLOOR - 10 - TARGET * SCALE
    f.stroke("seagreen")
    f.line(20, y, f.width - 20, y)                                       # the target height
    f.no_stroke()
    f.fill("black")
    f.text_size(13)
    for name, colour, body, controller in blocks:
        s = controller.summary()
        f.fill(colour)
        f.text(name, body.x - 40, 40)
        f.fill("black")
        f.text(f"height {height(body):.2f} m", body.x - 40, 58)
        settled = "not settled" if s["settled_at"] is None else f"settled at {s['settled_at']:.1f} s"
        f.text(settled, body.x - 40, 76)
        if s["settled_at"] is not None:
            left = 0.0 if abs(s["steady_error"]) < 0.005 else s["steady_error"]     # no "-0.00"
            f.text(f"error left {left:.2f} m", body.x - 40, 94)
    draw_chart(FLOOR + 50, f.height - 40)


f.run()
