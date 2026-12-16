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

**As** a learner with half an hour, **I want** one sketch with one value to change and a number that shows the
effect, **so that** I finish with something I can show.

**Acceptance criteria**
- [x] example 21: a ball dropped from 3 m; one value at the top (`BOUNCE`); each bounce's height on screen
- [x] a page, [docs/learn/ladder/30_minutes.md](../learn/ladder/30_minutes.md): run, change, show, in three
  10-minute steps, with the finish line stated
- [x] a test that follows the page: it edits the line the page names, and checks the effect the page describes
- [x] the ladder's front page, linked from the guide

**Design:** none needed · **ADRs:** — · **Status:** done

**Done notes:**
- The heights follow physics' rule for a bounce: it keeps `BOUNCE` of the speed, so `BOUNCE²` of the height. From
  3 m: 2.40, 1.06 and 0.25 m for 0.9, 0.6 and 0.3, against 2.43, 1.08 and 0.27. That rule is kept for the
  3-hour rung, as its first experiment, and the test checks it within 10 %.
- Changing a value on the public site needs an editor, which is Play's (reported to coordination). Until then
  the phone path is look-and-drag, and the page says so.

### FP-83: The 3-hour rung: predict, run, explain (points: 2)

**Status:** planned, after FP-77 (time as steps × step size) is merged. Three experiments with predictions on
paper: a fall time, a pendulum's period, a slide on a ramp. The explanation comes from `world.assumptions()`.
