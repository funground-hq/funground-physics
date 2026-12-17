# 3. Joints

<img src="../images/04_pendulums.png" width="420" align="right">

Examples: `04_pendulums.py`, `05_bridge.py`, `06_hill_car.py`.

A *joint* ties two bodies together (or a body to the world, when the second body is `None`). Each kind of
joint takes away some of the ways the bodies could move apart. That is all a machine is: bodies, and rules
about how they may move together.

```
 hinge        ●──o──●      pinned at one point: may only turn about it          (a door, an elbow, a wheel)
 rod          ●───────●    stays the same length; both ends may turn            (a stick, pinned at both ends)
 rope         ●┄┄┄┄┄┄┄●    no longer than its length; may go slack              (a string)
 spring       ●╱╲╱╲╱╲╱●    pulled back to its length, bouncing                  (suspension, a trampoline)
 slider       ●══▶ ●       may only slide along one line                        (a piston, a drawer)
 weld         ●■●          not allowed to move at all relative to each other   (glue)
 wheel        chassis ⊥ ●  a spinning wheel on a springy upright                (a car)
```

```python
world.hinge(a, b, x, y)                         # pin a to b at (x, y); b=None pins it to the world
world.rod(a, b, ax, ay, bx, by)                 # from the point (ax, ay) on a to (bx, by) on b
world.rope(a, b, ax, ay, bx, by, length=150)
world.spring(a, b, ax, ay, bx, by, stiffness=3, damping=0.2)
world.slider(a, b, x, y, direction=0, limits=(-50, 50))
world.weld(a, b, x, y)
world.wheel(chassis, wheel, motor_speed=0, strength=20, suspension=4)
```

A spring's `stiffness` is how many times a second it would bounce; `damping` from 0 (bounces for ever) to
1 (settles at once, without overshooting).

## Angles, limits and motors

A hinge's angle is 0 where the bodies were when you joined them, and grows as `a` turns clockwise.

* `limits=(-30, 60)` stops it turning further than those angles - a knee, a flipper.
* A *motor* turns it by itself: `motor_speed=180` aims for half a turn a second, using at most `strength`
  of turning force (newton-metres). A weak motor slows down under load; a strong one does not.
  Change it any time: `hinge.motor_speed = -180`.
* A hinge spring pulls it towards an angle: `spring=2, damping=0.5, target=45`.

Reading joints: `hinge.angle`, `hinge.speed`, and every joint's `force` - how hard it is being pulled,
in newtons. The bridge in example 05 breaks a joint when its force passes a limit:

```python
for joint in list(links):
    if joint.force > breaking_force:
        joint.remove()
```

## Real motors: a datasheet's limits

A plain motor has any speed you ask, up to its `strength`. A real one has two limits on its datasheet: a **top
speed** (how fast it turns with nothing to move) and a **stall torque** (the most turning force it has, held
still). The faster it turns, the less force it has left: none at all at its top speed.

```python
from funground_physics.motors import SG90

servo = world.servo(arm, None, x, y, SG90)    # a hinge driven as an SG90 micro servo drives it
servo.target = -45                            # degrees: a servo turns there by itself, within its travel
servo.stalled                                 # True when its load needs more than its stall torque
```

A **servo** is a motor with its own controller: give it an angle. Its **travel** is the angles it can reach.
Asked to hold more than its stall torque, it **stalls**: it stops short, or is pushed back, and
`world.problems()` says so. `world.assumptions()` says where each number came from.
The SG90 and MG996R included here are
TowerPro's figures as commonly published, labelled *typical*: sheets differ between sellers, so check yours.
[Example 25](../../examples/25_servos.py) lifts one weight with a small servo and a big one: predict where the
small one's arm ends up before you run it.

## A car, step by step

```
         ┌────────┐
     ┌───┘ cabin  └───┐   chassis: a box, plus a box for the cabin (one body, two parts)
     └─┬───────────┬──┘
       ⊥ suspension ⊥     wheel joints: each holds a wheel on a spring, lets it spin,
      (●)         (●)     and its motor turns it (clockwise drives right)
 ~~~~~~~~~~~~~~~~~~~~~~~~ ground through many points
```

Example 06 drives both wheels with `motor_speed` while an arrow key is held, and follows the car with a
*camera*: `f.translate(f.width / 3 - car.x, ...)` before `world.draw()` slides the whole world so the car
stays put on screen.

## Sensors: what a robot can know

A robot does not see the world; it reads sensors, and each reads like a real part, with its limits.

```python
from funground_physics.sensing import DistanceSensor, TiltSensor, TouchSensor, WheelSensor

eyes = DistanceSensor(car, 25, 0)      # an HC-SR04 on the nose: centimetres ahead, or None (no echo)
tilt = TiltSensor(car)                 # an MPU-6050: (tilt °, turning °/s)
bumper = TouchSensor(front)            # a microswitch: True when pressed with 0.5 N or more
rolled = WheelSensor(wheel, car)       # a 20-slot wheel: counts, 40 a turn, up whichever way it turns
```

| Sensor | Its range (always) | Its noise (`noise=True`) |
|---|---|---|
| distance (HC-SR04) | 2 to 400 cm: nearer or further, None | 0.3 cm; `respond=True`: one measurement every 60 ms |
| tilt (MPU-6050) | ±250 °/s and ±2 g: past them it stops | 6.4 mg and 0.08 °/s |
| touch (microswitch) | pressed from 0.5 N | its bounce is shorter than a step: not modelled |
| wheel turns (slot sensor) | it cannot tell which way it turns | the beam's edge, 0.5° |

The range is always on: a real sensor never reads past it. Noise is off until you ask for it, from a `seed`, so
a run repeats. `world.assumptions()` lists each sensor's figures and where they come from: the same as
funground-circuits' sensors, so a sensor reads alike there and here. [Example 28](../../examples/28_car_stops_before_a_wall.py)
drives a car at a wall and brakes when the distance sensor reads under 25 cm. **Predict:** what would the car do
if it started 1 cm from the wall? (The HC-SR04 reads None under 2 cm.)

## Three robots to start from

`funground_physics.robots` puts joints, servos and sensors together into three robots, each with one task, a small
program that does it, and a check that measures how well it did:

```
 Arm (2D)                      Car (2D)                            Walker (3D)
   ○──────○                     ┌──────────┐▮ bumper (touch)         ┌──────────┐
  /  lower  ◎ ← the point       │ chassis  │◁ HC-SR04 (distance)     │   body   │
 ○ upper                        └─◉────◉───┘                         ╱╲ ╱╲  ╱╲ ╱╲  hip and knee motors
 ▉ base                          slot sensor on a wheel              trot: diagonal legs together
 tip within 1 cm               nose within 5 cm of a mark          1 m in 10 s, upright
```

```python
from funground_physics.robots import Arm, Car, Walker

arm = Arm(world, 200, 300)     # two links, each turned by an SG90 servo
arm.reach(300, 200)            # works out the two angles by plane geometry; False if out of reach
check = arm.run(2.0)           # steps the world, its program before each step, then checks
check.done, check.text         # True, "the tip is 0.049 cm from the point: within 1 cm"
arm.describe()                 # its parts, joints, sensors and task, by name
```

The car counts slots on a wheel to know how far it has gone (**odometry**: distance from counting wheel turns),
and stops when the count says it is at the mark; the check measures where its nose really is. Wheels slip a
little, so the count runs ahead of the car. The walker reads no sensor: its program is a fixed rhythm (a sine
wave for each hip). Examples [29](../../examples/29_arm_reaches_a_point.py),
[30](../../examples/30_car_drives_to_a_mark.py) and [31](../../examples/31_walker_walks_a_metre.py) show one each.
**Predict:** if the car's wheels were smaller than it thinks, would it stop short of the mark or past it?

## Things to try

1. Make a chain: ten small boxes, each hinged to the next, the first to the world. Drag the end.
2. In example 05, lower the breaking force slider and drop a heavy weight (`w`).
3. In example 06, give the car a third wheel, or `suspension=1` (very soft).

**In short:** joints tie bodies together - hinge, rod, rope, spring, slider, weld, wheel. Hinges and
wheels can have motors (a target speed and a strength) and limits; every joint reports its force. Sensors read
distance, tilt, touch and wheel turns as real parts do: their range always, their noise when asked. Three
robots (an arm, a car, a walker) each have a task and a check that measures it.
