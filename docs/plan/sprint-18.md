# Sprint 18: lane B: a fair cross-entropy method, then PPO

| | |
|---|---|
| Dates | 2026-12-16 |
| Goal | Fix `cross_entropy`'s choice of what to return, for every learner using it; try PPO on standing; then ask whether the body can stand at all |
| Capacity | 13 points (coordination, 16 Dec: "fix cross_entropy's selection bug", then "FP-54, PPO, against the done test you proposed"; each its own PR on #21; then FP-98, a hand-written recovery controller, on #23; then FP-99, SIM-27 against its adopted line, on #24; then FP-100, a stepping explore, on #25; then FP-101, path step 1, on #26; then FP-102, path step 4, on #27) |
| Status | done, on branches; SIM-27 done against its adopted line; a scripted step cannot catch half the falls, on any body tried (FP-101, FP-102) |

## Stories

### FP-96: A fair cross-entropy method (points: 2)

Scope, from coordination: score each generation's candidates on a common seed set, or re-score the best so far on
the new seeds; return the final mean or a re-validated best, not a lucky generation-0 sample; a regression test
where a lucky early sample must not win; re-run SIM-7 and SIM-10's examples and correct any published number.

**As** anyone training with `cross_entropy`, **I want** what it returns to be what it learned, **so that** a score
is not one lucky start.

**Acceptance criteria**
- [x] each generation plays the best so far again on its own seeds; at the end the best and the final mean play
  `check` episodes (10) from seed 1500, and the better is returned
- [x] `tests/test_learn.py`: an environment that pays a bonus to a wrong answer on generation 0's seeds only; the
  old code returns −0.57 (the lucky answer), the new 0.5
- [x] every example that trains with it, re-run before and after; every published number that changed, corrected

**Design:** [DD-009](../design/DD-009-learn-to-stand.md) (where it was found) ·
[implementation notes](../developer/implementation_notes.md) · **Status:** done, on its own branch

**Done notes: what changed, before → after**

| Example | Published | Before | After | Page |
|---|---|---|---|---|
| 15 balance (SIM-10's lines) | 500 on new seeds | 500 | 500 | none to change |
| 15 balance: training lines | 720 episodes, seeds 1000–1078, 630 failed | as published | 762, seeds 1000–1509, 659 failed | [06](../learn/06_learning.md) corrected |
| 24 balance three ways (SIM-7) | 16.7 s on 10 of 10; kick 55 °/s | as published | the same | [3 hours](../learn/ladder/3_hours_balance.md): training lines corrected |
| 17 lander | lands 20 of 20 | 20 of 20 | **19 of 20** | [06](../learn/06_learning.md) corrected |
| 19 reach in 3D | about −100 (by hand −41) | −136.7 (by hand −43.1) | **−105.6** (by hand −43.1) | [06](../learn/06_learning.md) corrected; −41 was already off |
| learn to stand | DD-009's tables | 7, 7, 4 | 7, 3, 2 | [DD-009](../design/DD-009-learn-to-stand.md): a new section |

- Example 19's "about −100" was already wrong before the fix (it measured −136.7); the fix brings it close.
- Tests: one new; two updated for the new counts. The whole suite: 359 passed, 21 skipped.

### FP-97 (the backlog's FP-54): PPO against DD-009's test (points: 3)

Scope, from coordination: "FP-54, PPO, against the done test you proposed: 6 cm heel, push 5, unseen seeds 1–10,
beat standing still's 4. Keep it desktop-only if the dependencies are heavy, and say so." FP-54 as planned was a
Stable-Baselines3 example on Reach3D; this takes its place on the problem that needs it.

**As** a learner, **I want** to see what a neural-network learner does where the linear one failed, **so that** I
know whether the learner or the body is the limit.

**Acceptance criteria**
- [x] `tools/train_stand_ppo.py`: PPO on `Stand(push=5, heel=0.06)`, tested on seeds 1 to 10
- [x] ~~desktop only, and said so: the `ppo` extra, 4.2 GB with PyTorch~~ Reworked 17 Dec after Samir's Q-P1 answer
  ("Keep PyTorch out"): PPO is `tools/_ppo.py`, numpy only; no extra, no PyTorch, no Stable-Baselines3
  (FP-ADR-0048)
- [x] `tests/test_ppo.py`: the network's gradients, a small task learned the same each run, and `Stand` played as
  it is
- [ ] beat standing still's 4: **not met**. 4 of 10, and 15 against 15 on 40 seeds: a tie (with Stable-Baselines3,
  first: 5 of 10, 17 against 15)

**Design:** [DD-009](../design/DD-009-learn-to-stand.md) · **Status:** measured, not met; stopped for review

**Done notes:**
- Exploration noise of 1.0 (SB3's default): 0 or 1 of 10. A twentieth of it: 3 to 4. A million steps (6.5 minutes):
  4. Every number measured again with numpy PPO; DD-009 keeps the first Stable-Baselines3 run beside it.
- The training curve climbs from about 125 to about 150 steps an episode in a million steps; standing still lasts 192.
- Next, proposed: a hand-written controller that tries to recover from push 5, to learn whether the figure can.
- Tests: 3 new. The whole suite: 362 passed, 21 skipped.

### FP-98: Can the figure recover at all? A hand-written test of the body (points: 2)

Scope, from coordination: "a hand-written recovery controller for push 5 … PHY-14 PID controllers in an
ankle-then-hip strategy … if no reasonable controller beats it, write DD-009's conclusion … then propose a fair
SIM-27 done line".

**As** whoever sets SIM-27's test, **I want** to know whether the body can pass it, **so that** a learner is not
asked for the impossible.

**Acceptance criteria**
- [x] `tools/recover_stand.py`: an ankle-then-hip recovery controller from `control.PID`, tuned on seeds 500 to 519,
  tested on 1 to 40; the strongest response at full travel; push 4 with the heel as built
- [x] DD-009's conclusion: "push 5 needs a step; the test as written asks too much"
- [x] a proposed SIM-27 done line: push 4, the heel as built, beat standing still (3 of 10)

**Design:** [DD-009](../design/DD-009-learn-to-stand.md) · **Status:** done, on its own branch

**Done notes:**
- 0 of 90 recovery controllers beat standing still on the tuning seeds; the best ties on unseen ones (16 against
  15 of 40).
- At full travel, all 54 runs on the 6 fatal pushes fall; the best lasts at most 0.1 s longer. No servo stalls.
- The fatal pushes are along the feet, forward or backward; sideways it never falls.
- Push 4, 4 cm heel: standing still 3, the hand rule 5: recoverable, so a fair test.
- Tests: `tests/test_stand.py`, 11 (one more: full travel cannot catch seed 2's push).

### FP-99 (SIM-27): Learn to stand, against its adopted done line (points: 1)

Scope, from coordination: "run SIM-27 against that line with the fixed cross_entropy (#22) and with PPO (#23,
desktop). Report both, on seeds 1–10 and then on 1–40 … If either beats standing still clearly on 40, mark SIM-27
done in its PR."

**Acceptance criteria**
- [x] the line: push 4, the stand-in as built, seeds 1 to 10 never trained on: more than standing still's 3; then
  seeds 1 to 40, "clearly" being a one-sided sign test below 0.05, fixed before running
- [x] CEM (fixed): 7 of 10, 23 of 40 against 13; sign test 0.011. Three runs, the pick made on seeds 500 to 539
- [x] PPO, numpy (re-run 17 Dec, FP-ADR-0048), a million steps, three training seeds: 4, 5 and 5 of 10; 17, 20
  and 19 of 40 against 13; sign tests 0.17, 0.020 and 0.035. Two of three runs pass. (First run, Stable-Baselines3,
  one run: 5 of 10, 20 of 40; 0.008.)
- [x] honest lines: the training lines print with the result (`tools/check_sim27.py`)

**Design:** [DD-009](../design/DD-009-learn-to-stand.md) · **Status:** done: **SIM-27 is done against its adopted
line**

**Done notes:**
- A single CEM run is not reliable: runs score 23, 15 and 5 of 40. Three runs and a pick on held-out seeds pass.
- Nor is a single PPO run: one of numpy PPO's three does not pass. SIM-27's done rests on CEM's procedure.
- Tests: none new; the tool is the check.

### FP-100 (SIM-30, S-463): A recovery step, explored (points: 1, explore)

Scope, from coordination: "an explore only: write a design note (DD-010) with the cheapest way to get one recovery
step, a scripted step first, then a learned one; one measured spike if cheap; then stop for reviews".

**Acceptance criteria**
- [x] [DD-010](../design/DD-010-a-recovery-step.md): the time a step has, what it must do, the cheapest ways in order,
  and a proposed SIM-30 done line
- [x] a spike, `tools/step_spike.py` (25 s): 36 scripted steps on the six fatal pushes catch 1 of 6 at best (the
  slowest fall), at the MG996R's speed and with servos 4 times faster

**Design:** [DD-010](../design/DD-010-a-recovery-step.md) · **Status:** explored; stopped for review

**Done notes:**
- From 3° of lean to the fall: about 0.47 s. A 40° servo swing: about 0.2 s. A loaded leg cannot lift: the weight
  must move first.
- Next, proposed: a planned scripted step (capture point, phases) on a test where the fall is slow, before any
  learning.
- Tests: none new; the spike is a tool.


### FP-101 (SIM-30 path step 1): A planned scripted step (points: 2)

Scope, from coordination: "path step 1, the planned scripted step: capture point and shift → lift → swing → place
phases, on a slow-fall test case ... Stop when one scripted step catches at least half of the unseen seeds where
standing still falls, or when you can show it can't."

**Acceptance criteria**
- [x] the test case is named: SIM-27's push 4, heel as built, seeds 1-40 (27 falls standing still), tuned on 500-539.
  The 1 s shove was tried first and dropped: unfair, and a 6 cm heel never falls under it.
- [x] `tools/scripted_step.py`: the step (capture point; shift, lift and swing, place), the test, the trigger sweep, and the
  shove
- [x] `Stand(push_seconds=)`: a push can last longer than 0.1 s; 0 is refused
- [x] a result: no. The best of 192 settings outlasts the fatal kick on 6 of 27 unseen falls and stands on 4. It
  also fells 8 of the 13 seeds that stood. Overall it stands 9 of 40 against standing still's 13.

**Design:** [DD-010](../design/DD-010-a-recovery-step.md), "Path step 1, measured" · **Status:** done; stopped for
review

**Done notes:**
- No trigger works. An early one steps on harmless kicks and fells the figure; a late one is too late (sweep: 0 to 5
  of 29 caught).
- Per-leg actions (path step 2) were not needed: `Figure.pose` sets each leg.
- Next, proposed: path step 4 (the body) before a learned step.
- Tests: 2 new in `tests/test_stand.py`: the push length; one seed caught and one felled by the step.

### FP-102 (SIM-30 path step 4): What-if bodies for a step (points: 2, explore)

Scope, from coordination: "path step 4 (the body) ... an explore of what-ifs. Nothing gets adopted. Sweep the
cheapest body changes one at a time ... For each, report the standing-still fall rate and whether the best scripted
step then reaches at least half. Find the smallest change that does it, if one exists. Label all of it 'what-if, not
the built figure' ... the note ends with a recommendation and a question for Samir."

**Acceptance criteria**
- [x] `tools/body_what_ifs.py`: 14 what-ifs one at a time (heel, foot width, leg spacing, torso mass and height,
  servo speed) and 2 combinations; each says "what-if, not the built figure" in its lines
- [x] for each: how often standing still falls, and the scripted step, picked again for that body, on seeds 1-40
- [x] a result: none reaches half; the closest is feet 8 cm wide (11 of 28, and it never fells a stander). A 6 cm
  heel leaves nothing to catch: standing still never falls.
- [x] [DD-011](../design/DD-011-what-if-bodies-for-a-step.md) ends with a recommendation and a question for Samir

**Design:** [DD-011](../design/DD-011-what-if-bodies-for-a-step.md) · **Status:** explored; stopped for review

**Done notes:**
- Nothing adopted; the figure as built is unchanged.
- Tests: 1 new in `tests/test_stand.py`: a what-if body's lines say so, with traceable numbers.
