# Sprint 19: lane B: the same task four ways

| | |
|---|---|
| Dates | 2026-12-17 |
| Goal | Compare four ways of doing one task, fairly: the same unseen starts, the cost of each counted, a difference only with a sign test |
| Capacity | 2 points (coordination, 16 Dec: "SIM-11, the same task four ways, compared fairly", on #28) |
| Status | done, on a branch; stopped for review |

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
