# 29 · An arm that reaches a point: the first of three robots to start from (PHY-17).
#
# A small arm of two links, each turned by an SG90 servo. Click anywhere: the arm works out the two angles that put
# its tip there, by plane geometry (the triangle its two links make with the line to the point), and its servos turn
# to them. Its task is to get its tip within 1 cm of the point; the check underneath measures how near it got.
#
# Some points it cannot reach: too far (further than both links laid end to end), too near, or past what a servo
# can turn (an SG90 turns 90° either way from its middle). Predict first: can it reach straight above its shoulder?
#
# Keys: i: what the arm is made of · a: what its numbers rest on

import funground as f
from funground_physics import World
from funground_physics.robots import Arm

SCALE = 1000                 # pixels in a metre: 1 pixel is 1 mm

world = World(scale=SCALE)
arm = Arm(world, 200, 240)   # its shoulder, pixels
reachable = arm.reach(330, 180)


def setup():
    f.size(480, 400)


def mouse_pressed():
    global reachable
    reachable = arm.reach(f.mouse_x, f.mouse_y)


def key_pressed():
    if f.key == "i":
        print(arm.describe())
    elif f.key == "a":
        print(*(line.text for line in arm.lines() + world.assumptions()), sep="\n")


def draw():
    arm.control()
    world.update()
    f.background("whitesmoke")
    world.draw()
    tx, ty = arm.target
    f.no_fill()
    f.stroke("seagreen" if reachable else "crimson")
    f.circle(tx, ty, 2 * Arm.TOLERANCE * SCALE / 100)             # the circle the tip must end in
    check = arm.check()
    f.no_stroke()
    f.fill("black")
    f.text(f"task: {arm.task}", 12, 24)
    f.text("in reach" if reachable else "out of reach: too far, too near or past a servo's travel", 12, 46)
    f.text(check.text, 12, 68)
    f.text("click: a new point · i: its parts · a: its numbers", 12, 366)


f.run()
