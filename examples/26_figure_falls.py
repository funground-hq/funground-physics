# 26 · A figure in physics: each bone a body, each joint a hinge with its limits.
#
# A *rig* is what a figure is made of: bones, each with a parent, and joints between them that turn one way, within
# limits. Physics makes each bone a body and each joint a hinge. Nothing drives the joints here, so the figure is
# limp: dropped, it folds at its joints and falls, but no joint bends past its limits. A knee bends backwards only.
#
# This figure is a stand-in, built in code: a small two-legged robot, 33 cm tall and 0.97 kg, until FunGround's
# animation tools make rigs. Press a to print what it rests on.
# Keys: space drops it again · p pushes it forward · a prints its lines · drag to look round

import funground as f
from funground_physics.figure import Figure, stand_in
from funground_physics.three import World

world: World
figure: Figure


def build() -> None:
    global world, figure
    world = World(gravity=9.8)
    world.ground(size=3, tiles=12)
    world.view.target, world.view.distance, world.view.above, world.view.around = (0, 0, 0.15), 1.1, 20, 35
    figure = Figure(world, stand_in(), at=(0, 0, 0.15))


def setup():
    f.size(640, 480)
    build()


def draw():
    world.look_with_mouse()
    world.update()
    world.draw()
    f.fill("black")
    f.no_stroke()
    f.text_size(12)
    f.text("space: drop it again · p: push it · a: print its lines · drag to look round", 16, 22)
    x, y, z = figure.balance_point
    f.text(f"{figure.rig.name}: {figure.mass:.2f} kg, balance point {z * 100:.1f} cm above the ground", 16, 40)
    for i, joint in enumerate(figure.rig.joints[:5]):                 # the left leg; the right one mirrors it
        angle = figure.joints[joint.name].angle
        low, high = joint.limits
        f.fill("firebrick" if angle < low - 0.5 or angle > high + 0.5 else "black")
        f.text(f"{joint.name:<17} {angle:+5.0f}°   limits {low:+.0f}° to {high:+.0f}°", 16, 66 + 17 * i)


def key_pressed():
    if f.key == " ":
        build()
    elif f.key == "p":
        figure.root.push((0.8, 0, 0))
    elif f.key == "a":
        print(*figure.lines(), sep="\n")


f.run()
