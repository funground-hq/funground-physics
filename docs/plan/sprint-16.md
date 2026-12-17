# Sprint 16: lane B, milestone B2: a figure in physics, driven, learning to stand

| | |
|---|---|
| Dates | 2026-12-16 |
| Goal | A rigged figure falls as a body, its joints driven by servos, and a first attempt at learning to stand |
| Capacity | 6 points (coordination, 16 Dec: B2's PHY-23, PHY-24 and SIM-27, side-stepping ANI-21 with a stand-in) |
| Status | in progress, on branches, each with a pull request for coordination to review |

The portfolio IDs stay for matching: FP-92 is PHY-23, FP-93 is PHY-24, FP-94 is SIM-27. None has a card in
`roadmap/backlog/cards`; each scope comes from its `queue.md` row. ANI-21 (the rig format) is not built, so the
figure is a stand-in behind a small interface.

## Stories

### FP-92 (PHY-23): The rig becomes a physical body (points: 2)

Scope, from the queue row ("each bone a body, each joint a hinge with its limits, mass from the solid"; done when
"a rigged figure dropped into 3D physics falls and folds at its joints within their limits; mass and balance point
match"):
1. A small rig interface (bones, parents, joint points, axes and limits) that ANI-21's rig can fill later.
2. A stand-in rig built in code, a small biped, stated as a `simplified` line.
3. Each bone a body with the rig's mass, each joint a hinge with its limits; dropped, it folds within them.

**As** an animator whose figure will one day be rigged, **I want** physics to build it from the rig alone, **so
that** my figure falls and folds as a body would, with nothing to set up twice.

**Acceptance criteria**
- [x] `Bone`, `RigJoint`, `Rig` and `Rig.check()` in `funground_physics.figure`; any rig with these fields builds
  (tested with a second, two-bone rig)
- [x] `stand_in()`: 11 bones, 10 joints, 0.97 kg; its lines say it is a stand-in, masses given in code
- [x] `Figure(world, rig)`: mass and balance point are the rig's, to 10⁻⁹
- [x] dropped, it folds (knees past 30°) and falls; no joint more than 2° past a limit
- [x] [example 26](../../examples/26_figure_falls.py): drop it, push it, read its lines

**Design:** [FP-ADR-0039](../adr/0039-a-figure-is-built-from-a-small-rig-interface.md) · **Status:** done, on its
own branch

**Done notes:**
- Dropped from 15 cm: knees fold to 69°, hips to −34°, ankles stop at their 45° limit; the worst overshoot past a
  limit is 1.2°, as MuJoCo's soft limits allow.
- "Mass from the solid" is the rig's mass for now: the stand-in's masses are given in code, and say so. When rigs
  come from solids (PHY-10), the measured mass fills the same field.
- Tests: `tests/test_figure.py`, 10. The whole suite: 336 passed, 20 skipped.

### FP-93 (PHY-24): Motors at every joint, driven by targets (points: 2)

Scope, from the queue row ("Motors at every joint, driven by targets, with their limits from the rig"; done when
"each joint motor follows a target angle with a top speed and turning force; a pose from the timeline can drive the
body"):
1. A servo (FP-90's model) on every joint of a figure, its travel the joint's limits from the rig.
2. Targets by joint name; past a limit, the target stops at it and says so.
3. A stand-in timeline of poses that drives the body, until the animation tools have one.

**As** an animator, **I want** my figure's poses to drive real motors, **so that** I see which moves a real robot
could make, and which are too fast or too heavy.

**Acceptance criteria**
- [x] `Figure(world, rig, servos=spec | {joint: spec})`; each servo's travel is its joint's limits; a line says so
- [x] `figure.pose({joint: angle})` returns the targets it stopped at a limit; unknown joints are refused
- [x] `figure.stalled`; a stall is a diagnostic, as FP-90's
- [x] `Timeline([(t, pose), ...], loop)` and `at(t)`: keys blended joint by joint
- [x] [example 27](../../examples/27_figure_servos.py): a squat on a timeline, MG996R or SG90

**Design:** [FP-ADR-0040](../adr/0040-a-figures-servos-are-mounted-to-fit-its-joints.md) · **Status:** done, on
its own branch

**Done notes:**
- MG996R servos: it stands 10 s, and squats 40° over a second; the torso drops 0.17 m × (1 − cos 40°) = 4.0 cm,
  measured to 2 mm.
- SG90 servos: a 30° squat holds with the knees at exactly their stall torque, 0.177 N·m; at 40° the knees and
  ankles stall and it collapses.
- Sent straight to a 40° squat, it tips over (80° of lean) with no servo stalled: too fast, not too weak. 20° and
  30° survive the jump.
- The servo figures are FP-90's: labelled typical, not yet checked against a datasheet file.
- Tests: `tests/test_figure_servos.py`, 8. The whole suite: 345 passed, 20 skipped.
