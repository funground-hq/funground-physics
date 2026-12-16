# FP-ADR-0036: An environment on core's clock is a domain; observations are the agent step's own

| | |
|---|---|
| Status | Proposed; on branch `fp-87-env-on-clock`, waits for funground PR #40 (core's `Clock`) |
| Date | 2026-12-16 |
| Sprint | 14 |
| Story / design | FP-87 (the portfolio's SIM-1); builds on [FP-ADR-0035](0035-a-world-on-cores-clock-is-a-domain.md); core's ADR-P2 |

**Context.**
- SIM-1 asks for one environment contract on core's clock: reset, step, observe, act, reward, with physics'
  environment tests passing on it and a rule that observations never blend (ADR-P2).
- An `Environment` makes a fresh world for every episode (so a seed gives the same episode), and an agent step
  is `frame_skip` physics steps. Training calls `step(action)` as fast as it can, with no frames.
- Core's clock steps domains one fixed step at a time and blends drawing by `alpha`. A domain cannot be removed
  from it, so a world made afresh each episode cannot be the domain itself.

**Decision.**
- **The environment is the domain**, not its world: `env.join(clock, policy, seed)`. Each clock step is one
  physics step with the current action. Every `frame_skip` steps is an agent step: reward, done, a new
  observation, and the policy's next action. An episode that ends starts again at the next clock step, with
  seed + 1 (as the player does). The world inside is never joined to the clock itself.
- **One path.** `step(action)` and the clock run the same physics step (`_physics_step`) and the same agent-step
  ending (`_agent_step_done`), so the same seed and policy give the same episodes, bit for bit, either way.
- **Observations never blend.** `publish()` gives the last agent step's observation, as the agent saw it: not a
  drawing blend, and not a physics step in the middle of an agent step.
- **While joined**, `step()` refuses (the clock steps it, the policy acts), and `reset()` refuses unless the
  clock is back at step 0, when it starts the first episode again (coordination's working default for a clock
  reset, as for worlds in FP-ADR-0035).
- Duck-typed as in FP-ADR-0035: physics does not import core's clock.

**Consequences.**
- Physics' environment tests hold on the clock: `tests/test_env_on_clock.py` checks that every built-in
  environment gives the same episodes by clock and by `step()`. It also runs the balancing rule and the 3D reach
  by hand on the clock, checks three frame rates give the same episode, and checks the observation rules. It
  passes against core's own `Clock` (PR #40 at f90a9cb) and a stand-in.
- Headless training is unchanged: `step()`, learners and `as_gymnasium()` work as before.
- The player keeps its own accumulator for now. Moving it onto the clock belongs with Play's scene runner.
- Drawing an environment on the clock shows the newest physics step, unblended: the world inside is not joined.

**Alternatives.**
- **Join each episode's world.** That needs a clock that can remove domains, and it would publish world poses
  rather than what the agent sees.
- **One world for all episodes, reset in place.** Box2D's reset does not restore its contact caches, so a seed
  would no longer give exactly the same episode.
