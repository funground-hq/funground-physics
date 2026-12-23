# Sprint 19: lane B: the same task four ways

| | |
|---|---|
| Dates | 2026-12-17 |
| Goal | Compare four ways of doing one task, fairly: the same unseen starts, the cost of each counted, a difference only with a sign test; then learning in stages against learning directly; then the same seed, the same result, on every platform; then training steps a second, desktop and Pyodide; then search beside reward learning |
| Capacity | 9 points (coordination, 16 Dec: "SIM-11, the same task four ways, compared fairly", on #28; 17 Dec: "SIM-21, tasks in stages", on #29; then SIM-3, "same seed, same result", on #30; then SIM-5, "training steps per second", on #31; then SIM-28, "search beside reward learning", on #32) |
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

### FP-105 (SIM-3): Same seed, same result (points: 2)

Scope, from coordination: "SIM-3: same seed, same result. Run an environment on core's Clock on Linux and in the
browser (Pyodide ...), check they agree, add it to CI, and write up the Windows note."

**Acceptance criteria**
- [x] `tools/same_seed.py`: fingerprints of a World, Balance on core's Clock and by `step()`, a learner's weights
  and Reach3D on core's Clock; `--write` makes the reference, `--diverge` finds the first number that differs
- [x] `node tools/same_seed.mjs`: the same runs in Pyodide, against the same reference (in `ci/run_checks.sh --browser`)
- [x] Linux, Windows, macOS and Pyodide agree bit for bit on every 2D run and the learner; the 3D run is marked bound to the machine
- [x] CI runs it on Linux, Windows and macOS, Python 3.12 and 3.13; `tests/test_same_seed.py`
- [x] the Windows note, in [DD-014](../design/DD-014-same-seed-same-result.md)
- [x] [FP-ADR-0041](../adr/0041-numbers-read-back-and-random-draws-come-from-exact-arithmetic.md)

**Design:** [DD-014](../design/DD-014-same-seed-same-result.md) · **Status:** done; stopped for review

**Done notes:**
- At first Pyodide differed from Linux on every run. The maths library's `sin`, `cos`, `atan2`, `tanh` and `log`
  round differently in the last bit on a few per cent of inputs (glibc against musl). They now come from
  `_exact` (fdlibm in plain Python) wherever they touch physics or learning, reading back included.
- After that, Linux, Windows, macOS and Pyodide agree on every 2D run and the learner. MuJoCo does not: its own C code
  calls the C library, and Windows, macOS, Pyodide and GitHub's Linux runners each give their own 3D digest. 3D runs
  replay on the machine that made them, and the test checks that.
- Found on the way: core does not ship `funground._simulation` (its `pyproject.toml` does not list it), so CI's
  installed funground had no Clock and every Clock test skipped there. CI copies core's folder in until core
  ships it; reported to coordination.
- Tests: 5 new in `tests/test_same_seed.py`.

### FP-106 (SIM-5): Training steps per second (points: 1)

Scope, from coordination: "SIM-5, training steps per second ... measure desktop and Pyodide for a 2D task (Balance)
and the 3D task (Reach3D). Write it into RESULTS.md with the machine, Python version and run count, and say plainly
that Node/V8 is not a real browser page."

**Acceptance criteria**
- [x] `tools/steps_per_second.py` and `node tools/steps_per_second.mjs`: stepping alone, and training with every
  step counted, 5 runs each, median and range
- [x] [RESULTS.md](../../RESULTS.md): Balance and Reach3D, desktop and Pyodide, with the machine, the software and the
  run count; Node/V8 is not a browser page, said plainly
- [x] the Pyodide set-up shared by both Node tools (`tools/_pyodide.mjs`)

**Design:** [RESULTS.md](../../RESULTS.md) (a measurement; no design decision) · **Status:** done; stopped for review

**Done notes:**
- Training: desktop about 14,000 agent steps a second on Balance and 4,600 on Reach3D. Pyodide under Node about
  7,500 and 2,200, roughly half (54 % and 46 %).
- Found on the way: in Pyodide, a string returned to Node after the 5-run MuJoCo measure came back as zero bytes.
  The tool prints from Python instead; not investigated.
- Tests: 2 new in `tests/test_steps_per_second.py`.

### FP-107 (SIM-28): Search beside reward learning (points: 2)

Scope, from coordination: "Pick the simplest 2D movement task you already have ... where the score is distance
covered ... Solve it three ways: hand-written, a simple evolutionary search (with CEM as the baseline it extends), and
reward learning, CEM-sized or PPO only if it runs in the cloud. Show one table: tries, score, time, and unseen seeds
with sign tests fixed in advance."

**Acceptance criteria**
- [x] `tools/search_beside_reward.py`: `Crawler`, each seed with its own ground and body; by hand, random search,
  CEM, a (4+17) evolution strategy extending CEM, and PPO (it runs in the cloud, on the CPU)
- [x] one table: episodes and agent steps before the test, computer time, median distance on unseen seeds 1-40
- [x] learners trained 5 times each, scored by the median of the 5; two-sided sign tests at 0.05 / 6, fixed before
  the run
- [x] [DD-015](../design/DD-015-search-beside-reward-learning.md): the results and what is not claimed

**Design:** [DD-015](../design/DD-015-search-beside-reward-learning.md) · **Status:** done; stopped for review
**Later (23 Dec):** PPO is left out for now (FP-ADR-0049). Without Stable-Baselines3 the tool runs the other four
ways and prints `PPO: skipped` with the reason; a test checks it. The team note
([developer/ppo_left_out.md](../developer/ppo_left_out.md)) and the advanced users' optional path
([06_learning.md](../learn/06_learning.md#optional-ppo-desktop-only-advanced)) are on this branch.

**Done notes:**
- PPO > CEM > ES on every one of the 40 starts (p 1.8e-12 each). PPO also beats the hand-written rhythm (39 of 40).
  Median distance: PPO 736 px, CEM 278, by hand 80, ES 46.
- PPO took five times CEM's computer time for the same number of agent steps (426 s against 86 s).
- The simple evolution strategy lost to the CEM it extends: 3 of its 5 runs stalled. Reported as fixed in advance;
  not tuned afterwards.
- Added the same day, at coordination's request (SIM-28's done line names it): pure random search at CEM's budget.
  It covers 201 px on the median start: better than ES (35 of 40), worse than CEM (37 of 40). The threshold became
  0.05 / 10; every earlier verdict stands, and the re-run gave every earlier distance again to the pixel.
- Backlog: FP-108, FP-106's zero-byte string in Pyodide, as a bug note (not investigated).
- Tests: 5 new in `tests/test_search_beside_reward.py`.
