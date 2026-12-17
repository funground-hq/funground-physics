# Sprint 20: lane B: your own environment; where training runs; the learning ladder

| | |
|---|---|
| Dates | 2026-12-17 |
| Goal | Let a learner make an environment by naming what the agent sees, what it can do and how it is scored, on a world they build, without subclassing; then recommend where each task should train; then the learner ladder for learning agents |
| Capacity | 6 points (coordination, 17 Dec: "SIM-9, your own environment, on the Python side only", on #33; then SIM-29, "an explore of where training runs, as a design note only", on #34; then "lane B's learner ladder pages", on #35; then "an outline of lane B's 3-week page, as a design note only", on #36) |
| Status | done, on branches; stopped for review |

## Stories

### FP-109 (SIM-9): Your own environment (points: 2)

Scope, from coordination: "Give learners a small, documented way to name what the agent sees, what it can do and how
it's scored, on top of an existing World on core's Clock, without subclassing internals. Include one worked example
(for example "keep the ball in the cup"), training it with CEM, tests, and honest-model labels on the reward."
Play integration is the web lane's.

**Acceptance criteria**
- [x] `YourEnvironment(name, scene, sees=, does=, score=, ends=)`: a scene function and four named parts, no subclass
- [x] `Score` and `Ends` are sentences with their numbers as `Value`s; a number the values do not give is refused;
  the training lines repeat the sentence, labelled `simplified`
- [x] every part is called once when the environment is made, and a failing part is named
- [x] it runs on core's Clock exactly as by `step()` (a test)
- [x] example 28, keep the ball in the cup, trained with CEM; [the learning guide](../learn/06_learning.md) explains it
- [x] [FP-ADR-0042](../adr/0042-your-own-environment-is-a-scene-and-four-named-parts.md)

**Design:** [FP-ADR-0042](../adr/0042-your-own-environment-is-a-scene-and-four-named-parts.md) · **Status:** done; stopped for review

**Done notes:**
- Example 28: a cup that never moves keeps the ball 42 of 240 steps on 20 unseen episodes. After CEM (10
  generations of 20, about 10 s) it keeps it 212 of 240.
- Continuous actions only; example 17's subclass stays for drawing extras, discrete actions, 3D and state kept
  between steps.
- Tests: 8 new in `tests/test_your_environment.py`.

### FP-110 (SIM-29): Where training runs, an explore (points: 1)

Scope, from coordination: "an explore of where training runs, as a design note only. Use SIM-5's and SIM-28's numbers
to recommend where each task should train: the browser worker, the desktop, or a rented machine. Leave the rented
machine's row as "not measured: needs Samir's account and budget", with an estimate from public per-hour CPU prices
if you can cite them, or else mark it "unknown"."

**Acceptance criteria**
- [x] [DD-016](../design/DD-016-where-training-runs.md): each task's measured desktop time, its estimated browser time
  (SIM-5's share), and where it should train
- [x] what is measured and what is estimated, said apart; the lines between the three places given as choices
- [x] the rented machine "not measured: needs Samir's account and budget", with an estimate from cited public prices

**Design:** [DD-016](../design/DD-016-where-training-runs.md) · **Status:** done; stopped for review

**Done notes:**
- Recommendation: example-sized learners in the browser worker (estimated at about a minute or less); fair
  comparisons and PPO on the 3D figure on the desktop; only long sweeps on a rented machine, measured first.
  (Revised 17 Dec for numpy PPO, FP-ADR-0048: PyTorch is out, so it no longer decides where anything trains.)
- From public prices (AWS c7i.xlarge about $0.18 an hour; Hetzner CCX13 about €0.069 an hour), the computer time is
  cents. The real costs are the account and the set-up.
- No code; no tests.

### FP-111: Lane B's learner ladder (points: 2)

Scope, from coordination: "learner-facing consolidation, in docs and examples only. Write lane B's learner ladder
pages, matching what solids did for lane A (funground #55 and #56): 30 minutes: balance by hand, then on-off
(example 24). 3 hours: PID versus learned, including "time held alone is a weak score" (SIM-11), and your own
environment, the ball in the cup (example 28). 3 days: the Crawler four ways, plus why stages lost (SIM-21) and
when to move to the desktop (DD-016). Each page needs runnable, tested snippets, honest "how true is it" boxes, and
the predict, run, compare rhythm."

**Acceptance criteria**
- [x] [docs/learn/ladder/learning/](../learn/ladder/learning/README.md): 30 minutes, 3 hours, 3 days, and an index
- [x] every snippet runs in `tests/test_ladder_learning.py`, and prints what its page quotes (a computer's speed
  compared with the numbers left out); example 28's quoted lines too
- [x] "How true is it?" boxes on every page; predict, run, compare at every step
- [x] the crawler with five ways (random search included, as DD-015 now has)

**Status:** done; stopped for review

**Done notes:**
- New measured answers on the pages: a switch (on-off, band 0°) keeps the pole up 3.9 s against doing nothing's
  3.0, and a 4° band 1.8 s; a slower cup (`SPEED = 150`) learns to 169.5 of 240, not 211.9; one in-stages run and
  one direct run (seed 10) both hold 40 of 40, which is why DD-013 counted 20 runs.
- Checked, and real: 15 px cup sides also give a learned 211.9, because once the ball lands in the cup the learned
  policies keep it there and never touch a side (test seeds 1-20: 0 side contacts, 0 falls), so the score only
  counts steps after the ball first lands. The change does reach the scene (a still cup scores 62.25, not 41.5) and
  the learned weights differ; a policy trained with tall sides also scores 211.9 with low ones. No code fix.
- No package change. Tests: 9 new in `tests/test_ladder_learning.py`, about 95 s.

### FP-112: An outline of lane B's 3-week page (points: 1)

Scope, from coordination: "An outline of lane B's 3-week page, as a design note only, matching solids' funground #57.
Propose a cross-lane project: the printed balance figure or stand-in (solids), real servos driven from the simulated
Uno (circuits, SERVO), and a trained controller (physics), with sim-to-real honesty about what will differ. List the
skills week by week, the APIs that don't exist yet with their owning lane, and the open questions."

**Acceptance criteria**
- [x] [3_weeks_outline.md](../learn/ladder/learning/3_weeks_outline.md): the project, week by week with skills and
  predictions, and a table of what will differ between the simulation and the real figure
- [x] what does not exist yet, each with its owning lane; open questions
- [x] grounded in what exists: physics' `Figure`, `world.servo`, `learn.Stand`; circuits' `servo.rs` (in its Rust
  engine, not yet a Python part, read on `main` 17 Dec); solids' outline in funground #57

**Status:** done; stopped for review

**Done notes:**
- Recommends a one-servo stand-in first (the figure as one stiff piece on an ankle servo), because the full
  figure's best learned controller survives 7 of 10 pushes in simulation (DD-009), and a real one will do worse.
- No code; no tests.
