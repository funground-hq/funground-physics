# 31 · A walker that walks a metre: the third of three robots to start from (PHY-17).
#
# A four-legged robot in 3D. Each leg has a motor at the hip and one at the knee. Its program is a rhythm, a trot:
# diagonal legs swing together, each hip back and forth on a sine wave, each knee bending as its leg swings forward
# so the foot clears the floor. It reads no sensor at all. Its task: walk 1 m in 10 s, without tipping over.
#
# Change one number and predict: what happens if the hips swing further (h), or the rhythm is faster (r)? Some
# rhythms walk backwards, some fall over. A learner (examples 15 to 18) could search for a better one.
#
# Keys: h / H: hips swing more / less · r / R: faster / slower rhythm · space: again · i: its parts
#       a: what its numbers rest on · drag to look round

import funground as f
from funground_physics.robots import Walker
from funground_physics.three import World

hip, hz = Walker.HIP, Walker.HZ


def build() -> None:
    global world, walker
    world = World()
    world.ground(size=40, tiles=20)
    walker = Walker(world)
    walker.HIP, walker.HZ = hip, hz                 # this walker's own rhythm; the class keeps the tested one
    world.view.target, world.view.distance, world.view.above = (0.5, 0, 0.1), 2.6, 25


def setup():
    f.size(640, 480)
    build()


def key_pressed():
    global hip, hz
    changes = {"h": ("hip", 2), "H": ("hip", -2), "r": ("hz", 0.1), "R": ("hz", -0.1)}
    if f.key in changes:
        name, by = changes[f.key]
        hip, hz = (hip + by, hz) if name == "hip" else (hip, round(hz + by, 1))
        build()
    elif f.key == " ":
        build()
    elif f.key == "i":
        print(walker.describe())
    elif f.key == "a":
        print(*(line.text for line in walker.lines() + world.assumptions()), sep="\n")


def draw():
    if world.time < Walker.SECONDS:
        walker.control()
        world.update()
    world.view.target = (walker.parts["body"].x, 0, 0.1)          # follow it
    world.look_with_mouse()
    world.draw()
    f.fill("black")
    f.text_size(14)
    f.text(f"task: {walker.task}", 16, 24)
    f.text(f"hips ±{hip:g}° (h/H) · rhythm {hz:g} a second (r/R) · space: again", 16, 44)
    f.text(walker.check().text if world.time >= Walker.SECONDS else
           f"{world.time:.1f} s: {walker.walked():.2f} m so far", 16, 64)


f.run()
