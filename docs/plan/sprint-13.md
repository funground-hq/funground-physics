# Sprint 13: defaults taken: 3D says what 2D says, and the world on core's clock

| | |
|---|---|
| Dates | 2026-12-16 |
| Goal | The 3D world states how MuJoCo shares friction and bounce, and that there is no air, as the 2D world does since FP-83; a physics world can run as a domain of core's simulation clock |
| Capacity | 3 points (coordination's "go" of 16 Dec: ADR-P1 to P3 accepted by default; building only, nothing merged) |
| Status | in progress, on branches, each with a pull request for coordination to review |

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

**Status:** planned. Stacked on funground PR #40 (core's `Clock`, ADR-P2), which is not merged.
