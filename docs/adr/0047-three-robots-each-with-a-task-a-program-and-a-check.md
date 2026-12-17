# FP-ADR-0047: Three robots to start from, each with one task, its own program and a check that measures it

| | |
|---|---|
| Status | Proposed; on branch `fp-118-three-robots` |
| Date | 2026-12-17 |
| Sprint | 26 |
| Story / design | PHY-17 (FP-118); builds on PHY-16 (FP-117, FP-ADR-0046) |

**Context.**
- PHY-17: "Three robots to start from: an arm, a wheeled car, a walker". Coordination (17 Dec) set the library half:
  a named, inspectable arm, car and walker, each with one task and a check that the task can be done (reach a
  point, drive to a mark, walk a distance); reuse #42's sensors on the car; one example each.
- The other half, "opens in Play", needs Play's code. This repository does not have it.
- The 3D walker is to stay within what MuJoCo already gives on main: boxes, capsules, hinges with angle motors.

**Decision.**
- **`funground_physics.robots`**: `Arm` (2D), `Car` (2D) and `Walker` (3D). Each is built into a world you give it.
- **Inspectable by name**: `parts` (bodies), `joints` (hinges, servos, wheels, welds), `sensors`, and `describe()`.
- **One task, one program, one check** for each:

  | Robot | Its program (`control()`, before each step) | Its check (`check()`) |
  |---|---|---|
  | Arm: two links, two SG90 servos | plane geometry (two-link inverse kinematics), elbow down if the servos' travel allows, else elbow up | tip within 1 cm of the point |
  | Car: example 28's car and its four sensors | counts wheel slots to the mark, slowing in the last 30 cm; sets off gently; brakes for anything nearer than 25 cm | nose within 5 cm of the mark, bumper never pressed |
  | Walker: a 2.88 kg four-legged stand-in, eight motors | a fixed trot: hips ±12° on a sine wave, knees bend 35° as the leg swings forward, 1 step a second | at least 1 m forward in 10 s, body upright (its up direction never below 0.9) |

- **The check measures what the robot cannot see**: the car's check uses where its nose really is, not its count.
  A `Check` holds the task, done or not, the measured value, the needed value and a sentence. `check.line()` is
  an honest line whose numbers trace to its values.
- `run(seconds)` steps the world by hand with the program before each step. A sketch calls `control()` before
  `world.update()` instead.
- **The car sets off gently** (at most 20 °/s more each step). Found while building it: at full power from rest
  its wheels spun, and the count ran 5% ahead of the car (stopping 10 cm short of a 150 cm mark). With the ramp,
  1% (1.6 cm short).
- **The walker's rhythm comes from a sweep**, not a learner: 27 rhythms near it, 10 s each. The nine with hips
  ±12° all walked 0.95 to 1.38 m upright. Three tipped over (up below 0.9), all at 1.1 steps a second with hips ±15° or ±18°. Some
  rhythms walk backwards: the sign of the hip's swing decides which way.

**Consequences.**
- Measured: the arm's tip ends 0.05 cm from a point in reach; the car stops 1.6 cm short of a 150 cm mark (it
  counts 150.1 cm); the walker walks 1.3 m in 10 s, its body never tilting past 0.99.
- A lesson can start from a working robot and change one thing: the mark, the point, the rhythm. The check says
  at once whether it still works.
- The walker is a stand-in, labelled so: made-up densities, ideal motors (2 N·m, no datasheet), no sensors.
  It is a starting point for learning a gait (examples 15 to 18), not a model of a real robot.
- With noise on, a car stopped with its wheel's slot edge under the beam keeps counting (the jitter crosses the
  edge each step). That is #42's sensor as designed: the car has already braked, so its task is unaffected.
- Not done: opening them in Play (needs Play), a 3D car or arm, sensors in 3D.

**Alternatives.**
- **The robots as rigs, through `figure.Rig`**: a rig is a chain of bones with servos for 3D; the 2D arm and the car
  (wheels, welds, sensors) do not fit it. Kept for 3D figures.
- **A learned gait for the walker**: slower to test, and not needed for a starting point. The fixed rhythm is
  what a learner would improve on.
- **The check from the robot's own sensors** (the car's count): it would pass when the wheels slip. Measuring
  the truth is the point of a check.
