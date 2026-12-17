# Sprint 26: lane B: three robots to start from

| | |
|---|---|
| Dates | 2026-12-17 |
| Goal | PHY-17: "Three robots to start from: an arm, a wheeled car, a walker" (the library half) |
| Capacity | 3 points (coordination, 17 Dec: "a named, inspectable arm, car and walker, each with one task and a check that the task can be done (reach a point, drive to a mark, walk a distance); reuse #42's sensors on the car; one example each. Name 'opens in Play' as the remaining half. Base on #42, and keep the 3D walker within what MuJoCo already gives you on main. One PR, then rest.") |
| Status | done, on a branch; stopped for review |

Off #42 (FP-117, sensors).

## Stories

### FP-118 (PHY-17): Three robots, the library half (points: 3)

**Acceptance criteria**
- [x] `funground_physics.robots`: `Arm` (2D), `Car` (2D), `Walker` (3D), each with `parts`, `joints`, `sensors`
  by name and `describe()` (FP-ADR-0047)
- [x] each has one task, a program (`control()`) and a `check()` measuring the task: the arm's tip within 1 cm of a
  point; the car's nose within 5 cm of a mark, its bumper unpressed; the walker 1 m in 10 s, upright
- [x] the car carries #42's four sensors: it counts wheel slots to the mark and brakes for anything nearer than
  25 cm
- [x] the walker uses only boxes, capsules and hinges with angle motors: what MuJoCo gives on main
- [x] each robot's lines and each check's line are traced by core's `untraced()`
- [x] examples [29](../../examples/29_arm_reaches_a_point.py) (click a point),
  [30](../../examples/30_car_drives_to_a_mark.py) (move the mark; a wall in the way) and
  [31](../../examples/31_walker_walks_a_metre.py) (change the rhythm)
- [x] tests: 17 in `tests/test_robots.py`; a section in the joints guide

**Remaining half (not this repository):** open each robot in Play, FunGround's editor, to change and run. That
needs Play's code.

**Status:** done; stopped for review

**Done notes:**
- The car's wheels spun at full power from rest: its count ran 5% ahead, and it stopped 10 cm short of a 150 cm
  mark. It now sets off gently: 1.6 cm short.
- The walker's rhythm was found by a sweep of 27 rhythms. Which way it walks depends on the sign of the hips'
  swing; three of the 27 tipped over.
- The arm tries elbow down, then elbow up, so it can reach straight above its shoulder within the SG90's ±90°.
