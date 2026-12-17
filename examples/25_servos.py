# 25 · Servos with real limits: a small one and a big one lift the same load.
#
# A servo is a motor with a controller inside: tell it an angle and it turns there. A real one has limits, printed
# on its datasheet: a top speed (how fast it turns with nothing to move) and a stall torque (the most turning force
# it has, when held still). Here an SG90 micro servo and an MG996R lift the same weight on a 15 cm arm.
#
# Held level, the load and the 60 g arm need a turning force of  9.8 × (load × 0.15 m + 0.06 kg × 0.075 m)  N·m.
# If that is more than the servo's stall torque, it cannot hold them: the arm sinks until their pull, which grows
# less as the arm hangs down, matches the stall torque. Predict where: it hangs at the angle below level whose
# cosine is  stall torque ÷ what they need held level. Then watch.
#
# Keys: up and down change the load · space: lift to 45° or back to level · a: what the numbers rest on

import math

import funground as f
from funground_physics import World
from funground_physics.motors import MG996R, SG90

LOAD = 0.30                  # kilograms at the end of each arm
ARM = 0.15                   # metres
ARM_MASS = 0.06              # kilograms: a much lighter arm than its load would shake (Box2D's welds go soft)
SCALE = 1000                 # pixels in a metre: 1 pixel is 1 mm
LIFTED = -45                 # degrees: clockwise is positive, so lifting the arm is negative
PIVOTS = {SG90: (110, 230), MG996R: (400, 230)}

world: World
servos = []
target = LIFTED


def build() -> None:
    """A fresh world with the current load: a servo, an arm and a weight for each part."""
    global world, servos
    world = World(scale=SCALE)
    servos = []
    for spec, (x, y) in PIVOTS.items():
        world.box(x - 32, y + 20, 40, 40, fixed=True).fill = "dimgray"          # the servo's case
        arm = world.box(x + ARM * SCALE / 2, y, ARM * SCALE, 10, density=ARM_MASS / (ARM * 0.01))
        arm.fill = "burlywood"
        weight = world.ball(x + ARM * SCALE, y, 20, density=LOAD / (math.pi * 0.01 ** 2))
        weight.fill = "steelblue"
        world.weld(weight, arm, x + ARM * SCALE, y)
        servo = world.servo(arm, None, x, y, spec)
        servo.target = target
        servos.append(servo)


def needs() -> float:
    """The turning force the load and the arm need to be held level, N·m: each weight × how far out it is."""
    return 9.8 * (LOAD * ARM + ARM_MASS * ARM / 2)


def resting(servo) -> str:
    """Where the page predicts the arm ends up."""
    if servo.spec.stall_torque >= needs():
        return f"predicted: it holds {-target:.0f}°"
    sag = math.degrees(math.acos(servo.spec.stall_torque / needs()))
    return f"predicted: it sinks to {sag:.0f}° below level"


def setup():
    f.size(600, 480)
    build()


def draw():
    world.update()
    f.background("ivory")
    world.draw()
    f.fill(0)
    f.no_stroke()
    f.text_size(12)
    f.text(f"load {LOAD:.2f} kg on a {ARM * 100:.0f} cm arm: held level, they need {needs():.3f} N·m   "
           "(up / down: change the load)", 12, 22)
    for servo, (x, y) in zip(servos, PIVOTS.values()):
        spec = servo.spec
        rows = [spec.name,
                f"stall torque {spec.stall_torque:.3f} N·m",
                f"top speed {spec.top_speed:.0f} °/s",
                f"angle {-servo.angle:+.0f}° (up is +)",
                f"torque now {abs(servo.torque):.3f} N·m",
                resting(servo),
                "STALLED" if servo.stalled else "holding" if servo.arrived else "turning"]
        for i, row in enumerate(rows):
            f.fill("firebrick" if row == "STALLED" else 0)
            f.text(row, x - 90, y + 80 + 18 * i)
        used = min(1.0, abs(servo.torque) / spec.stall_torque)          # how much of its torque it is using
        f.fill(225)
        f.rect(x - 90, y + 214, 180, 8)
        f.fill("firebrick" if used > 0.95 else "seagreen")
        f.rect(x - 90, y + 214, 180 * used, 8)
    f.fill(0)
    f.text("space: lift or level · a: what the numbers rest on (printed)", 12, f.height - 14)


def key_pressed():
    global LOAD, target
    if f.key == "up":
        LOAD = round(LOAD + 0.05, 2)
        build()
    elif f.key == "down":
        LOAD = round(max(0.05, LOAD - 0.05), 2)            # a weight of nothing would have no mass
        build()
    elif f.key == " ":
        target = 0 if target == LIFTED else LIFTED
        for servo in servos:
            servo.target = target
    elif f.key == "a":
        print(*world.assumptions(), sep="\n")
        print(*world.problems(), sep="\n")


f.run()
