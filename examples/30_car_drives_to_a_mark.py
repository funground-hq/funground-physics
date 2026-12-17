# 30 · A car that drives to a mark: the second of three robots to start from (PHY-17).
#
# The robot car from example 28, with the same four sensors, now has a task: stop with its nose on a mark, within
# 5 cm. It cannot see the mark. It knows how far it has gone only by counting the slots of a wheel as it turns, so it
# drives until the count says it is there, slowing near the end. The check measures where its nose really is.
#
# Predict first: if the wheels slip, does the car stop short of the mark or past it? Then press w to put a wall in
# the way: its distance sensor brakes it before it hits, and the check says it did not get there.
#
# Keys: left and right move the mark · w: a wall in the way or not · n: noise on or off · space: again
#       i: what the car is made of · a: what its numbers rest on

import funground as f
from funground_physics import World
from funground_physics.robots import Car

SCALE = 200                  # pixels in a metre: 2 pixels a centimetre
FLOOR = 330
START = 90                   # where the car's middle starts, pixels

mark_cm = 150
wall = False
noise = False


def build() -> None:
    global world, car
    world = World(scale=SCALE)
    world.ground([(0, FLOOR), (720, FLOOR)], friction=0.9)
    if wall:
        world.box(500, FLOOR - 70, 20, 140, fixed=True).fill = "firebrick"
    car = Car(world, START, FLOOR, noise=noise, seed=1)
    car.drive_to(mark_cm)


def setup():
    f.size(720, 400)
    build()


def key_pressed():
    global mark_cm, wall, noise
    if f.key in ("left", "right"):
        mark_cm = max(20, min(250, mark_cm + (10 if f.key == "right" else -10)))
    elif f.key == "w":
        wall = not wall
    elif f.key == "n":
        noise = not noise
    elif f.key == "i":
        print(car.describe())
        return
    elif f.key == "a":
        print(*(line.text for line in car.lines() + world.assumptions()), sep="\n")
        return
    elif f.key != " ":
        return
    build()


def draw():
    car.control()
    world.update()
    f.background("whitesmoke")
    world.draw()
    x = car._start + mark_cm * SCALE / 100                       # the mark, where the check looks for the nose
    f.stroke("seagreen")
    f.line(x, FLOOR - 60, x, FLOOR + 20)
    f.no_stroke()
    f.fill("black")
    f.text(f"task: {car.task}", 12, 24)
    f.text(f"mark {mark_cm} cm · it counts {car.counted():.1f} cm · really gone {car.travelled():.1f} cm", 12, 46)
    if car.braked_for:
        f.text(f"braked for {car.braked_for}:", 12, 68)
        f.text(car.check().text, 12, 90)
    f.text(f"left/right: mark · w: wall {'in' if wall else 'out'} · n: noise {'on' if noise else 'off'} · "
           "space: again · i, a", 12, 366)


f.run()
