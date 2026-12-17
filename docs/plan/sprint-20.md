# Sprint 20: lane B: your own environment; where training runs

| | |
|---|---|
| Dates | 2026-12-17 |
| Goal | Let a learner make an environment by naming what the agent sees, what it can do and how it is scored, on a world they build, without subclassing; then recommend where each task should train |
| Capacity | 3 points (coordination, 17 Dec: "SIM-9, your own environment, on the Python side only", on #33; then SIM-29, "an explore of where training runs, as a design note only", on #34) |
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
