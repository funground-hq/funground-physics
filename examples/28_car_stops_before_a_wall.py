# 28 · A car that stops before a wall: four simulated sensors (PHY-16).
#
# A small robot car drives at a wall. An ultrasonic distance sensor (an HC-SR04) on its nose measures how far the wall
# is; when it reads less than STOP_CM, the motors brake. A touch switch on the bumper says if it ever hit the wall, a
# slotted wheel counts how far it rolled, and an MPU-6050 feels it pitch as it brakes.
#
# Each sensor reads like the real part: the HC-SR04 sees only from 2 to 400 cm (further or nearer it gives None, no
# echo), the MPU-6050's gyroscope stops at ±250 °/s, the wheel counts up whichever way it turns. Press n to turn
# their noise on: the readings wander as a real one's do. Predict first: does the car still stop in time?
#
# Keys: space starts again · n: noise on or off · a: what the sensors rest on

import funground as f
from funground_physics import World
from funground_physics.sensing import DistanceSensor, TiltSensor, TouchSensor, WheelSensor

SCALE = 200                  # pixels in a metre: 2 pixels a centimetre
STOP_CM = 25                 # brake when the wall is nearer than this
WALL_X = 690                 # pixels
WHEEL_CM = 6.5               # the wheels' diameter
SPEED = 1200                 # degrees a second the motors turn the wheels while driving

noise = False
world: World
car = None


def build() -> None:
    """A fresh world: the floor, the wall, and the car with its sensors."""
    global world, car, wheels, front, eyes, bumper, rolled, tilt, stopped_at
    world = World(scale=SCALE)
    world.ground([(0, 330), (720, 330)], friction=0.9)
    world.box(WALL_X + 10, 260, 20, 140, fixed=True).fill = "firebrick"
    car = world.box(90, 300, 50, 14, density=2.0)                 # a 25 cm chassis
    car.fill = "steelblue"
    wheels = []
    for dx in (-17, 17):
        w = world.ball(90 + dx, 312, WHEEL_CM * SCALE / 100, friction=1.2)
        w.fill = "black"
        w.data = world.wheel(car, w, motor_speed=SPEED, strength=2, suspension=8, damping=0.7)
        wheels.append(w)
    front = world.box(117, 300, 4, 12, density=0.5)               # a bumper on the nose, with a switch behind it
    front.fill = "gold"
    world.weld(front, car, 115, 300)
    eyes = DistanceSensor(car, 25, 0, noise=noise, respond=noise, seed=1, ignore=[front])   # on its nose, ahead
    bumper = TouchSensor(front, ignore=[car] + wheels)             # pressed if the bumper hits anything
    rolled = WheelSensor(wheels[0], car, noise=noise, seed=2)
    tilt = TiltSensor(car, noise=noise, seed=3)
    stopped_at = None


def control() -> None:
    """The car's whole program: read the distance; brake if the wall is near, otherwise drive."""
    global stopped_at
    cm = eyes.read()
    braking = cm is not None and cm < STOP_CM
    for w in wheels:
        w.data.motor_speed = 0 if braking else SPEED                # 0 with the motors' strength: a brake
        w.data.strength = 4 if braking else 2
    if braking and stopped_at is None:
        stopped_at = world.time


def setup():
    f.size(720, 400)
    build()


def key_pressed():
    global noise
    if f.key == " ":
        build()
    elif f.key == "n":
        noise = not noise
        build()
    elif f.key == "a":
        print(*world.assumptions(), sep="\n")


def draw():
    control()
    world.update()
    f.background("whitesmoke")
    world.draw()
    x, y, ex, ey = eyes.where()
    cm = eyes.read()
    f.stroke("orange" if cm is not None else "silver")
    f.line(x, y, x + (cm * SCALE / 100 if cm is not None else 40), y)
    lean, turning = tilt.read()
    f.fill("black")
    f.text(f"distance {'no echo' if cm is None else f'{cm:.1f} cm'}  ·  bumper "
           f"{'PRESSED' if bumper.read() else 'clear'}", 12, 24)
    f.text(f"rolled {rolled.distance(WHEEL_CM):.0f} cm ({rolled.read()} counts)  ·  pitch {lean:+.1f}°, "
           f"{turning:+.0f} °/s", 12, 46)
    f.text(f"noise {'on' if noise else 'off'} (n)  ·  space: again  ·  a: what the sensors rest on", 12, 68)


f.run()
