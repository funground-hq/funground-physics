# Sprint 12: the learner ladder, physics' rungs

| | |
|---|---|
| Dates | 2026-12-16 |
| Goal | Each rung of the learner ladder (30 minutes, 3 hours, 3 days) has a path a learner can follow, an outcome they can show, and a test that runs the path end to end |
| Capacity | 5 points (the maintainer's direction of 16 Dec; plan approved by coordination, order P3 → P1 → P2) |
| Status | in progress, on branches, each with a pull request for coordination to review |

## Stories

### FP-81: Day 2 of the flagship: the balance point, and a tilt table (points: 2)

**As** a learner on Day 2 of the cup project (solids' ladder, funground PR #38), **I want** the physics world to
tell me my cup's balance point and the angle it really goes over at, **so that** I can compare them with my Day 1
prediction.

**Acceptance criteria**
- [x] `body.balance_point`: the centre of mass in the world, in metres (one name; pages print it in mm with its
  unit)
- [x] `world.tilt_table(body)`:
  - tilts the floor, not the cup, so physics alone decides when it goes over;
  - the tilt rate is an assumption line;
  - the result gives the angle it went over at next to the balance point's prediction.
- [x] example 20 prints the balance point, and `t` runs the tilt table
- [x] tests run the path end to end: a tall box and the stand-in cup go over within a few degrees of their
  predictions

**Design:** none needed (a property and a small class) · **ADRs:** — · **Status:** done

**Done notes:**
- With solids' real code (scratch copy of `fs-scene-resources`), example 20's cup:
  - weighs 65.4 g;
  - has its balance point 25.8 mm above its base;
  - is predicted to go over at 49.0°, as solids' Day 1 sketch says ("leans 49° before it tips");
  - goes over at 50.4° in physics.
- The 1.4° is for the learner to explain, which is the point of the rung:
  - it counts as over once it has turned 3° on the board;
  - its collision boxes' edge is inside the drawn edge by up to a cell.

### FP-82: The 30-minute rung: change one value, see the effect (points: 1)

**Status:** planned. One page, one path (example 01's bounce), and a test that runs it. Changing a value on the
public site needs an editor, which is Play's; until then, phones look and drag.

### FP-83: The 3-hour rung: predict, run, explain (points: 2)

**Status:** planned, after FP-77 (time as steps × step size) is merged. Three experiments with predictions on
paper: a fall time, a pendulum's period, a slide on a ramp. The explanation comes from `world.assumptions()`.
