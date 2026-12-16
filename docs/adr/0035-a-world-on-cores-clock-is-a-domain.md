# FP-ADR-0035: A world on core's clock is a domain; while joined, the clock owns step size and time

| | |
|---|---|
| Status | Proposed; on branch `fp-85-clock-domain`, waits for funground PR #40 (core's `Clock`) |
| Date | 2026-12-16 |
| Sprint | 13 |
| Story / design | FP-85; builds on [FP-ADR-0033](0033-time-is-steps-times-the-step-size.md); core's ADR-P2 (accepted by default, coordination's "go" of 16 Dec); coordination's review of FP-77 |

**Context.**
- Core's ADR-P2 gives a scene one simulation clock (funground PR #40, `funground._simulation.Clock`). Its step `h`
  is fixed for the run, and its time is `n × h`. Each step, it calls every **domain**'s `advance_to(t)`, then
  its `publish()`. Circuits and physics are its first domains.
- A physics world already has its own fixed-step clock (FP-77, FP-ADR-0033). On its own, that clock lets the
  learner change `step_size` and `time` mid-run, and `update()` reads the frame time itself.
- Coordination's review of FP-77: keep that for a world on its own; on core's clock, those setters must refuse.

```
 core's Clock, h fixed      tick(frame) ─▶ n += 1 ─▶ world.advance_to(n·h) ─▶ world.publish()
                                                         │                      │
 the physics world          joined: steps to n·h ◀───────┘   {"time", "steps", named bodies' poses}
                            draws with the clock's alpha
```

**Decision.**
- **`world.join(clock)`** makes the world a domain: it checks the clock's step is the world's `step_size` (else
  a `ValueError` that says which `step_size` to make the world with), sets the world's time to the clock's
  `t`, and calls `clock.add(world)`. A world joins one clock only. `world.clock` says which.
- **`advance_to(t)`** steps until the world's time is `t` (one step on the clock's lattice); thrust and twist act
  for that step, and the problem checks run, as for `step()`.
- **`publish()`** gives `{"time", "steps"}` and each **named** body's pose: `(x, y, angle)` in 2D (pixels,
  degrees), `position` in 3D (metres). Unnamed bodies are not published: a name is how another domain refers
  to a body.
- **Drawing blends by the clock's `alpha`**, so pause and catch-up look the same in every domain.
- **While joined, these refuse** with a `RuntimeError` that says why and what to call instead: setting
  `step_size` ("the scene's clock keeps one step for the whole run"), setting `time`, `update()` (tick the
  clock), `step()` (the clock's `step()`), and `restore()` (the clock's time does not go back).
- **`reset()` follows the clock.** Coordination's working default for core is a `Clock.reset()` that puts `t` and
  `n` back to 0 and then calls `reset()` on every domain. So a joined world resets once its clock is at step 0,
  and before that refuses with "reset the clock, which resets every world on it".
- **Duck-typed.** Physics does not import `funground._simulation`: any object with `add`, `h`, `t` and `alpha`
  can be joined, so physics still runs with a FunGround that has no clock yet.

**Consequences.**
- On a clock, a world gives the same states as on its own (the same `state_hash` after the same steps), at any
  frame rate: `tests/test_clock_domain.py`, against core's own `Clock` (PR #40 at f90a9cb) and a stand-in
  that keeps ADR-P2's contract. The core tests skip until funground has the clock.
- A world on its own is unchanged: every FP-77 test still passes.
- A scene's reset is core's to decide (coordination has taken it to core as an ADR-P2 question). Until core's
  `Clock` has `reset()`, nothing can bring a joined world's clock back to 0, so its own `reset()` refuses; the
  stand-in clock in the tests has the working default, and the test of it skips for core's clock until then.
- Learning loops (`funground_physics.learn`) keep their own worlds, off any clock: an episode resets.

**Alternatives.**
- **Let a joined world keep its setters, and let the clock follow.** Two domains would then disagree about `h`,
  which ADR-P2 rules out.
- **Silently ignore the setters while joined.** A learner's change would do nothing and nothing would say so,
  against the honest model.
- **Physics imports core's `Clock` and wraps it.** That ties every physics install to a FunGround with the clock,
  and adds nothing that the four names do not give.
