# Sprint 13: defaults taken: 3D says what 2D says, and the world on core's clock

| | |
|---|---|
| Dates | 2026-12-16 |
| Goal | The 3D world states how MuJoCo shares friction and bounce, and that there is no air, as the 2D world does since FP-83; a physics world can run as a domain of core's simulation clock |
| Capacity | 3 points (coordination's "go" of 16 Dec: ADR-P1 to P3 accepted by default; building only, nothing merged) |
| Status | done, on branches, each with a pull request for coordination to review |

## Stories

### FP-84: 3D says how touching bodies share their numbers, and that there is no air (points: 1)

**As** a learner comparing a 3D prediction with what happened, **I want** the 3D world to say how two touching
bodies share friction and bounce, **so that** I can explain a slide or a bounce the way the 2D world lets me.

**Acceptance criteria**
- [x] each rule measured in MuJoCo before it was written
- [x] lines in `world.assumptions()`: how touching bodies share friction and bounce; how exact a bounce is; no air
- [x] the default lines count fixed bodies too, as in 2D
- [x] tests check each line against a measurement

**Design:** none needed · **ADRs:** — · **Status:** done

**Done notes:**
- Measuring found that **the 3D bounce was mis-calibrated**: it kept about the square root of `bounce` of the
  speed (0.6 kept 0.76; 0.3 kept 0.56). The damping scale went from 50 to 100 (`BOUNCE_DAMPING`), so `bounce` now
  means what it means in 2D: the share of the speed kept. Measured for a 20 cm ball and box dropped 0.3 to 3 m:

  | Steps a second | speed kept is `bounce`, give or take |
  |---|---|
  | 60 (the default), 240 | 0.07 |
  | 30 | 0.13 |

  The line says the band for the world's own step size, and that it was not measured below 30 steps a second.
  Every 3D scene with a bounce now bounces lower. The FP-53 check scene has balls with bounce 0.3, so its
  `state_hash` is now `6f9fe4ee304a3218`, the same natively (Linux) and in Pyodide (`wasm/three_smoke.mjs`);
  Windows, which has its own digests (FP-ADR-0027), moves from `7890bf612cc6d2c5` to `9440778110488b18` (CI, 3.12
  and 3.13).
- MuJoCo's sharing rules differ from Box2D's, and the lines say so: friction is the larger of the two (MuJoCo's
  default for geoms of equal priority); bounce is the **smaller** of the two, and a bounce of zero counts as none
  given. (Our bounce is a stiff spring with damping, set per geom; MuJoCo combines two such springs by keeping
  the more damped one.) In 2D, bounce is the larger.
- "there is no air" (`ideal`) while MuJoCo's medium is empty, which funground never changes.
- "it does not bounce back" is now said only when nothing in the world bounces: in 3D a body with no bounce of
  its own comes back up off a bouncy floor.
- Not changed: the public site, which still shows the old bounce until it is republished (that waits for Samir).

### FP-85: A physics world as a domain of core's simulation clock (points: 2)

**As** a scene that steps circuits and physics together, **I want** a physics world to step with core's one
clock, **so that** every domain reaches the same times, and nothing a learner sets can make them disagree.

**Acceptance criteria**
- [x] `world.join(clock)`; `advance_to(t)` and `publish()`, as core's ADR-P2 asks of a domain (2D and 3D)
- [x] while joined, setting `step_size` and `time`, `update()`, `step()`, `reset()` and `restore()` refuse,
  each with a sentence saying why and what to do instead; a world on its own keeps them
- [x] the same states on the clock as on its own, at any frame rate
- [x] tested against core's own `Clock` (funground PR #40) and a stand-in that keeps its contract

**Design:** [FP-ADR-0035](../adr/0035-a-world-on-cores-clock-is-a-domain.md) · **Status:** done, waits for
funground PR #40

**Done notes:**
- Built on branch `fp-85-clock-domain`, stacked on FP-84. Physics does not import core's clock (duck-typed:
  `add`, `h`, `t`, `alpha`), so nothing breaks before PR #40 merges. CI installs FunGround's `main`, which has
  no clock yet, so there the 9 core tests skip and the 10 stand-in tests run. Here, with PR #40's code at
  f90a9cb on the path, all 19 pass, and the whole suite gives 272 passed, 1 skipped.
- A scene's reset is an ADR-P2 question with core. Following coordination's working default (`Clock.reset()`
  zeroes the clock, then resets every domain), a joined world resets once its clock is at step 0, and otherwise
  refuses, pointing to the clock.
