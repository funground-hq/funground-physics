# Sprint 20: lane B: your own environment

| | |
|---|---|
| Dates | 2026-12-17 |
| Goal | Let a learner make an environment by naming what the agent sees, what it can do and how it is scored, on a world they build, without subclassing |
| Capacity | 2 points (coordination, 17 Dec: "SIM-9, your own environment, on the Python side only", on #33) |
| Status | done, on a branch; stopped for review |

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
