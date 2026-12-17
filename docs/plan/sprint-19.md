# Sprint 19: lane B: the same task four ways

| | |
|---|---|
| Dates | 2026-12-17 |
| Goal | Compare four ways of doing one task, fairly: the same unseen starts, the cost of each counted, a difference only with a sign test; then learning in stages against learning directly |
| Capacity | 4 points (coordination, 16 Dec: "SIM-11, the same task four ways, compared fairly", on #28; 17 Dec: "SIM-21, tasks in stages", on #29) |
| Status | done, on branches; stopped for review |

## Stories

### FP-103 (SIM-11): The same task four ways (points: 2)

Scope, from coordination: "SIM-11 ... lane B1's 2D balance (reuse SIM-7's pieces): by hand, on-off, PID and learned,
all on the same unseen seeds. One table of tries, score and time, with honest lines and a sign test where you claim
a difference. Run it in the cloud, or keep the learned part CEM-sized."

**Acceptance criteria**
- [x] `tools/four_ways.py`: four ways and a floor (doing nothing) on seeds 1-40; tuning on 1000-1009; the learner
  trains on 1000 onwards
- [x] one table: tries before the test, computer time preparing, time up, whole episodes, hardest kick
- [x] a sign test for every pair, at 0.05 / 6 fixed before the run; honest lines, each traceable
- [x] [DD-012](../design/DD-012-the-same-task-four-ways.md): the results and what is not claimed

**Design:** [DD-012](../design/DD-012-the-same-task-four-ways.md) · **Status:** done; stopped for review

**Done notes:**
- PID > learned > on-off > the model of a person. Every pair passes the sign test (p below 0.001).
- PID and the learner both hold all 40 starts; only the kick test tells them apart (72 against 54 °/s). The learner
  was ready in 762 tries and about 6 s; PID's tuning took 1455 tries and about 40 s.
- "By hand" is a model of a person, and it does worse than doing nothing. A person's row needs a person: example 24.
- Tests: 4 new in `tests/test_four_ways.py`.

### FP-104 (SIM-21): Learning in stages (points: 2)

Scope, from coordination: "SIM-21, tasks in stages, easy first and then harder ... stage 1 small starting leans and
no kicks, stage 2 larger leans, stage 3 adds kicks. The learner moves on when it reaches a score threshold fixed in
advance. Show the progress visibly ... Compare it against training directly on stage 3 for the same budget, on
unseen seeds, with a sign test."

**Acceptance criteria**
- [x] `tools/stages.py`: `Staged(stage)`, three stages; in stages moves on at 475 of 500 steps, fixed in advance,
  using the learner's own after-each-generation hook (no package change)
- [x] a printed stage log, one row a generation, with a bar for the best score
- [x] the same budget for both ways (1412 episodes each), tested on stage 3's unseen seeds 1-40, with a sign test
- [x] [DD-013](../design/DD-013-learning-in-stages.md): the results, how stage 3 was chosen, what is not claimed

**Design:** [DD-013](../design/DD-013-learning-in-stages.md) · **Status:** done; stopped for review

**Done notes:**
- At 60 °/s kicks both ways held every test start: no difference to find. At 240 °/s (chosen from the direct way
  alone) the 5-run comparison fixed in advance gives directly better, p 0.038, but one stuck run decides it.
- The follow-up, 20 runs each, compared run by run: directly holds all 40 starts on 14 runs, in stages on 5; p
  0.0042. Learning directly is better here.
- Why: generations spent on easy stages are not spent on the hard one, and the gate can stall (3 of 20 runs never
  reached stage 3).
- Tests: 4 new in `tests/test_stages.py`.
