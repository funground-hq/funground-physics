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

**As** a learner with an afternoon, **I want** experiments I can predict on paper and then run, with the world
telling me what it simplifies, **so that** I can explain every difference between my prediction and the result.

**Acceptance criteria**
- [x] example 22: four experiments behind one value (`EXPERIMENT`): a fall, a pendulum, a ramp, a bounce. On
  screen: the formula's answer, physics' measurement and the difference; `a` prints `world.assumptions()`
- [x] a page, [docs/learn/ladder/3_hours.md](../learn/ladder/3_hours.md): predict, run, explain for each, with
  worked answers folded away, and the finish line (the table) stated
- [x] every difference is explained either by a line of `world.assumptions()` or by the formula's own
  simplification, and the page says which kind each is
- [x] tests follow the page: each tolerance is the line that explains it
- [x] built on FP-77 (`world.time` = steps × step size), merged into this branch

**Design:** none needed · **ADRs:** — · **Status:** done

**Done notes:**

| Experiment | Formula | Physics | Explained by |
|---|---|---|---|
| fall from 3 m | √(2h/g) = 0.782 s | 0.783 s | the step line: measured to the nearest 1/60 s |
| pendulum, 2 m, 10° | 2π√(L/g) = 2.838 s | 2.850 s | the step line: each swing is timed to a step |
| pendulum, 45° | 2.838 s | 2.950 s | the formula: it is for small swings; × (1 + θ²/16) gives 2.950 |
| ramp 30°, block friction 0.2 | g(sin − 0.2 cos) = 3.20 m/s² | 1.96 m/s² | the new sharing line: √(0.2 × 0.6) = 0.346 gives 1.96 |
| bounce 0.6 from 3 m | e²h = 1.08 m | 1.061 m | the step line: 1.069 m at 240 steps a second, 1.079 m at 960 |

- The ramp found a gap in the honest model: the world never said how two touching bodies share friction and
  bounce, so the ramp's 0.6 had no explanation. Three 2D world lines are new (measured first: friction is
  √(a × b), bounce the larger; Box2D's bounce threshold is 1 m/s):
  - "two bodies that touch share friction as √(a × b) of their two frictions, and bounce as the larger of their
    two bounces" (`simplified`);
  - "a body that hits slower than 1 m/s does not bounce at all" (`simplified`, Box2D's default);
  - "there is no air: nothing slows a moving body down unless you set its drag" (`ideal`; gone when every moving
    body has drag).
- The default lines now count fixed bodies too (friction and bounce; not density, which does nothing on a body
  that does not move): "5 fixed bodies have funground's default friction, 0.6" is what explains the ramp.
- Follow-up, not done here: the 3D world does not yet say how MuJoCo shares friction between touching bodies, or
  that there is no air. The 3-hour rung is 2D, so it does not need them; 3D should say the same for parity.
