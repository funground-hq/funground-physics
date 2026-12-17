# FP-ADR-0042: Your own environment is a scene function and four named parts, with a reward that says itself

| | |
|---|---|
| Status | Proposed |
| Date | 2026-12-17 |
| Sprint | 20 |
| Story / design | FP-109 (the portfolio's SIM-9); builds on FP-ADR-0036 (an environment on core's Clock) and FP-86 (honest training lines) |

**Context.**
- Until now, a learner's own environment meant subclassing `Environment` and filling in five methods (example 17).
  That means learning a class, `self`, overriding and the base's attribute names before saying anything about the
  task.
- SIM-9 asks for a small, documented way to name what the agent sees, what it can do and how it is scored, on top
  of a world, without subclassing internals. Play integration is the web lane's job.
- The honest model (core's ADR-P3) says a learner should know what a run assumed. For learning, the biggest
  assumption is the reward: an agent learns what it is paid for, which may not be what we meant.

**Decision.**
- `YourEnvironment(name, scene, sees=..., does=..., score=..., ends=..., max_steps=...)` in
  `funground_physics.learn`:
  - `scene(world, random)` builds a fresh world each episode and returns its parts (a dict, read as `it.cup`);
  - `sees`: name → function of the parts giving one number (or `(function, low, high)`);
  - `does`: name → function of the parts and one number from -1 to 1. Continuous actions only;
  - `score`: a `Score(sentence, function, *values)`;
  - `ends`: optionally, an `Ends(sentence, function, *values)`.
- **The reward must say itself.** A `Score` or `Ends` whose sentence quotes a number that none of its `Value`s
  gives is refused when it is made, using `honest.traceable`, the same check the training lines pass. The sentence
  becomes the first training line, labelled `simplified`.
- **Mistakes are found at once.** Making the environment builds the scene once (seed 0) and calls every part.
  A failing part, or one that gives something other than a number, is named in the error.
- It is an `Environment` underneath, built by the package, not by the learner. So every learner, the player,
  `as_gymnasium()` and `join(clock, policy)` take it unchanged.

**Consequences.**
- A new environment is one function and one call (example 28: keep the ball in the cup, trained by CEM from 42 to
  212 of 240 steps on unseen seeds).
- Errors in a reward's description become errors, not silent gaps in the training lines.
- Example 17's subclass route stays, for what this does not cover: drawing extras, discrete actions, 3D worlds,
  state kept between steps (a reward on *change*, as example 17 pays).
- The parts are plain functions, so they can be tested on their own.

**Alternatives.**
- **Decorators on a class** (`@env.sees def ...`): still a class to learn, and the order of observations hides in
  the order of methods.
- **Infer observations from the bodies** (every position and speed): easy to call, but it hides the most
  important design choice, what the agent sees, and gives it unscaled numbers.
- **Let the reward sentence be optional**, as `reward_text` is on a subclass: then most rewards would go unsaid.
  This route is for learners, so it asks for the sentence.
