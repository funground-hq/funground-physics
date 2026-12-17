# 27 · A servo at every joint: the figure follows a timeline of poses.
#
# Example 26's figure was limp. Here every joint has a servo (example 25): give it an angle and it turns there, as
# fast as its top speed and as hard as its stall torque allow, never past the joint's limits from the rig.
# A *timeline* gives a pose at each moment: here, stand, then squat, then stand again, every 4 seconds.
#
# Predict before you switch: in the deep squat the knees carry most of the weight. Can SG90 micro servos (0.18 N·m)
# hold it, or only MG996Rs (0.92 N·m)? Keys: 1 MG996R · 2 SG90 · d deeper squat · p push · a lines · drag to look
# The timeline takes a second to squat. Sent there at once, every servo turns at its top speed together, and the
# figure tips over: not too weak, too fast (tests/test_figure_servos.py measures it).

import funground as f
from funground_physics.figure import Figure, Timeline, stand_in
from funground_physics.motors import MG996R, SG90
from funground_physics.three import World

DEPTH = 40                   # degrees at the hip in the squat; the knee bends twice as far, the ankle as the hip
SIDES = ("left", "right")

world: World
figure: Figure
spec = MG996R


def squat(depth: float) -> dict[str, float]:
    """The thighs lean forward `depth`, the shins back twice as far, the feet stay flat: the torso goes straight down."""
    pose = {}
    for side in SIDES:
        pose |= {f"hip pitch {side}": -depth, f"knee {side}": 2 * depth, f"ankle pitch {side}": -depth}
    return pose


def timeline() -> Timeline:
    return Timeline([(0.0, squat(0)), (1.0, squat(0)), (2.0, squat(DEPTH)), (3.0, squat(DEPTH)), (4.0, squat(0))],
                    loop=True)


def build() -> None:
    global world, figure, moves
    world = World(gravity=9.8)
    world.ground(size=3, tiles=12)
    world.view.target, world.view.distance, world.view.above, world.view.around = (0, 0, 0.15), 1.0, 15, 35
    figure = Figure(world, stand_in(), servos=spec)
    moves = timeline()


def setup():
    f.size(640, 480)
    build()


def draw():
    figure.pose(moves.at(world.time))
    world.look_with_mouse()
    world.update()
    world.draw()
    f.fill("black")
    f.no_stroke()
    f.text_size(12)
    f.text(f"servos: {spec.name}, stall torque {spec.stall_torque:.2f} N·m · squat {DEPTH}° · "
           "keys 1 2 d p a", 16, 22)
    f.text(f"torso {figure.root.position[2] * 100:.1f} cm up · time {world.time:.1f} s", 16, 40)
    for i, name in enumerate(("hip pitch left", "knee left", "ankle pitch left")):
        servo = figure.servos[name]
        state = "STALLED" if servo.stalled else ""
        f.fill("firebrick" if servo.stalled else "black")
        f.text(f"{name:<17} {servo.angle:+5.0f}° (aim {servo.target:+.0f}°)  torque {abs(servo.torque):.2f} N·m"
               f"  {state}", 16, 64 + 17 * i)


def key_pressed():
    global spec, DEPTH
    if f.key in ("1", "2"):
        spec = MG996R if f.key == "1" else SG90
        build()
    elif f.key == "d":
        DEPTH = 40 if DEPTH >= 60 else DEPTH + 10
        build()
    elif f.key == "p":
        figure.root.push((0.5, 0, 0))
    elif f.key == "a":
        print(*figure.lines(), sep="\n")
        print(*world.problems(), sep="\n")


f.run()
