# Changelog

What changes for someone using funground-physics, newest first. Each entry names its story; the sprint pages in
[docs/plan](docs/plan/README.md) have the detail.

## Unreleased

### Added

- `funground_physics.robots`: three robots to start from, each with named parts, one task, its own program and a
  check that measures the task. `Arm` (2D, two SG90 servos): its tip within 1 cm of a point. `Car` (2D, the four
  sensors): its nose within 5 cm of a mark, by counting wheel slots. `Walker` (3D, a trotting four-legged
  stand-in): 1 m in 10 s, upright. Examples 29, 30 and 31 (PHY-17, FP-118, FP-ADR-0047).
- `funground_physics.sensing`: simulated sensors for 2D worlds that read like their real parts: `DistanceSensor`
  (HC-SR04: 2 to 400 cm, else None), `TiltSensor` (MPU-6050: ±250 °/s and ±2 g, saturating at its counts),
  `TouchSensor` (a microswitch: pressed from 0.5 N) and `WheelSensor` (a 20-slot wheel: counts up either way).
  Noise and response are off by default; their figures match funground-circuits'. Example 28: a car that brakes
  before a wall (PHY-16, FP-117, FP-ADR-0046).

### Behaviour change

- **The honest model is core's** (FP-116, FP-ADR-0045). `Assumption`, `Explanation` and `Value` are
  `funground.core_contracts`' own classes when FunGround is installed (FunGround from main), and `traceable()` is
  core's `untraced()`. Without FunGround, a copy of core's module gives the same lines. With FunGround installed,
  `import funground_physics` now loads it (about 0.1 s).

- **`cross_entropy` returns what it learned, not a lucky early sample** (FP-96). It now compares on the same seeds:
  each generation re-plays the best so far, and at the end the best and the final mean each play 10 more
  episodes (seeds 1500 to 1509, `check=`) and the better is returned. Training plays a few more episodes, and
  its lines say so. Example 17's lander now lands 19 of 20, not 20; example 19 reaches −106, not −137.
- **3D: `bounce` is now the share of its speed a body keeps, as in 2D** (FP-84). Before, a 3D bounce kept about
  the square root of its value: `bounce=0.6` kept 0.76 of the speed, `bounce=0.3` kept 0.56. Now 0.6 keeps
  0.6, give or take 0.07 at 60 steps a second, so **every 3D scene with a bounce bounces lower than before**:
  - [example 10](examples/10_first_3d_world.py) (balls with `bounce=0.5`);
  - [example 11](examples/11_printed_parts.py) (balls with `bounce=0.3`);
  - the public demo, once it is republished.

  For the old feel, use the square root of the old value: what was `bounce=0.6` is now about `bounce=0.77`.

### Fixed

- Example 15 tests its policy on seeds it never trained on (2000 onwards); before, its "new" episodes were seeds it
  had trained on. The new training lines showed it (FP-86).

### Added

- `stand_in(heel=...)` and `Stand(heel=...)`: a longer heel, a stated change to the figure that its lines name
  (FP-95). With 6 cm, standing still survives the training push on 10 of 10 seeds
  ([DD-009](docs/design/DD-009-learn-to-stand.md)).
- `Stand(shaped=True)`: a reward that pays less for lean and lean speed, and says so (FP-95). Measured in
  [DD-009](docs/design/DD-009-learn-to-stand.md): no gain, because the learner never uses it.
- `Stand(knees=True)`: the crouch as a fifth action (FP-95). Measured in
  [DD-009](docs/design/DD-009-learn-to-stand.md): no reliable gain; still not 9 of 10.
- `learn.Stand`: the stand-in figure, pushed three times, keeps its balance with its ankles and hips; a first
  attempt at learning it, measured in [DD-009](docs/design/DD-009-learn-to-stand.md): 7 of 10, not yet 9 (FP-94).
- A servo at every joint of a figure: `Figure(world, rig, servos=MG996R)`, `figure.pose({...})`, and a stand-in
  `Timeline` of poses ([example 27](examples/27_figure_servos.py), FP-93).
- A figure in 3D physics: `Figure(world, rig)` makes each bone a body and each joint a hinge with its limits,
  from a small rig interface; `stand_in()` is a two-legged robot built in code until the animation tools make rigs
  ([example 26](examples/26_figure_falls.py), FP-92).
- Convex pieces made once, used everywhere: `three.save_pieces(...)` and `three.load_pieces(...)`, so CoACD's
  pieces from a desktop collide the same in the browser. The concave-shape bake-off and its decision: DD-008,
  FP-ADR-0038 (FP-91).
- Motors and servos with real limits: `world.servo(...)` and `world.motor(...)` in 2D and 3D, with a datasheet's
  stall torque, top speed and travel (SG90 and MG996R included); an overloaded servo stalls and says so
  ([example 25](examples/25_servos.py), FP-90).
- A second 3-hour path on the learner ladder: balance a pole by hand, with a PID controller, then trained, all on
  the same starts ([example 24](examples/24_balance_three_ways.py), FP-89).
- Controllers: `funground_physics.control` has on-off, proportional and PID, each keeping its error step by
  step; `world.on_step` runs your code before every fixed step; [example 23](examples/23_controllers.py) plots
  the three (FP-88).
- A learning environment can run on core's simulation clock: `env.join(clock, policy, seed)`; it publishes each
  agent step's observation, never blended (FP-87).
- Every training run says its reward, its tries, its seed, the seeds its episodes used, and how episodes failed:
  `policy.training.lines()` (FP-86). The player shows the episode's seed.
- A 2D or 3D world can join core's simulation clock as a domain: `world.join(clock)` (FP-85).
- 3D `world.assumptions()` says how touching bodies share friction (the larger) and bounce (the smaller), how
  exact a bounce is at the world's step size, and that there is no air (FP-84).
- 2D `world.assumptions()` says how touching bodies share friction (√(a × b)) and bounce (the larger), that a
  hit slower than 1 m/s does not bounce, and that there is no air (FP-83).
- The learner ladder: the 30-minute rung (FP-82, example 21) and the 3-hour rung (FP-83, example 22).
- `body.balance_point` and `world.tilt_table(body)` for the cup project's Day 2 (FP-81).
- The honest model: labels, `world.assumptions()`, `world.problems()` and `world.on_problem` (FP-78 to FP-80).
- `world.time` is steps × step size; `world.dropped_seconds` (FP-77).
