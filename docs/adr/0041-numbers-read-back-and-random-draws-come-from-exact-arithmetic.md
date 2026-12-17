# FP-ADR-0041: Numbers read back from the engines, and a learner's random draws, come from exact arithmetic too

| | |
|---|---|
| Status | Proposed |
| Date | 2026-12-17 |
| Sprint | 19 |
| Story / design | FP-105 (the portfolio's SIM-3), [DD-014](../design/DD-014-same-seed-same-result.md); extends FP-ADR-0027 |

**Context.**
- FP-ADR-0027 made the numbers we *give* the engines exact: built from `+ − × ÷` and `sqrt` only, which IEEE 754
  rounds the same on every machine.
- SIM-3 asks for "same seed, same result": one environment, run on core's Clock natively and in the browser
  (Pyodide), must give the same episode. The first try did not: every 2D run, and the learner, differed between
  Linux and Pyodide.
- Four more places used the platform's maths library (glibc on Linux, musl in Pyodide), which rounds `sin`, `cos`,
  `atan2`, `log` and `tanh` differently in the last bit on a few per cent of inputs:
  - **reading back an angle:** box2d-python returns a body's angle as `math.atan2(s, c)`, and builds a rotation
    from an angle with `math.cos` and `math.sin`;
  - **the environments' own maths:** observations and kicks use `sin`, `cos` and `atan2`;
  - **a learner's actions:** a continuous action is `tanh` of the policy's sum;
  - **a learner's random draws:** CPython's `random.gauss` uses `log`, `cos` and `sin`. The stream of random
    numbers is the same everywhere (Mersenne Twister, integer arithmetic); the normal draws made from it are not.

**Decision.**
- `funground_physics/_exact.py` grows fdlibm's `atan`, `atan2`, `asin`, `acos`, `exp`, `log` and `tanh`, and
  `cos_sin_radians` (an exact Cody-Waite reduction, then the same kernels as `cos_sin_degrees`).
  fdlibm is Sun's freely distributable maths library: the reference most C libraries started from.
- `gauss(rng, mu, sigma)` draws as CPython's `random.gauss` does, from the same stream and in the same order, with
  `_exact`'s `log`, `cos` and `sin`. It agrees with CPython to about 4e-16 and the stream stays in step.
- The 2D adapter reads a body's angle from its rotation's sine and cosine with our `atan2`, and builds rotations
  with our `cos_sin_radians`, through box2d's C interface; it no longer calls box2d-python's angle helpers.
- The environments, the learners (`random_search`, `hill_climb`, `cross_entropy`, continuous actions) and the 3D
  maths helpers use `_exact` in place of `math` for these functions.
- **MuJoCo's runs are bound to the machine.** MuJoCo's own C code turns positions into rotations with the C
  library's `sin` and `cos`. We cannot replace those, so a 3D episode replays exactly only on the machine that
  made it. Pyodide, Windows and even two Linux x86-64 machines with the same glibc each give their own.
  `tools/same_seed.py` marks those runs (`PLATFORM_BOUND`): they are reported, not failed, elsewhere.
- CI checks it: every machine in the matrix runs `tools/same_seed.py` against the Linux reference. Pyodide is
  checked by `node tools/same_seed.mjs`, in `ci/run_checks.sh --browser`.

**Consequences.**
- 2D environments, a `World` and the learners give the same bits on Linux, Windows and in Pyodide (macOS was
  not yet seen: DD-014).
- No pinned result changed: our functions agree with glibc on 82 % to 99 % of inputs, and in the cases measured
  the episodes did not move.
- A little slower: Python versions of these functions cost about 1 µs a call. An agent step calls a few.
- New code must use `_exact`, not `math`, for any of these functions on a path that changes physics or learning.
  Drawing, the camera and printed text may keep `math`.

**Alternatives.**
- **Round the observations:** that hides a difference, but it still grows inside the physics.
- **Ship our own MuJoCo build with fdlibm:** it would make 3D portable, but it is a fork to maintain. Ask
  upstream first (FP-64).
- **Use numpy's maths functions:** numpy uses its own SIMD code on some machines and the C library on others,
  so it is no more the same everywhere.
