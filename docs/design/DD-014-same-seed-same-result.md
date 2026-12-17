# DD-014: Same seed, same result

| | |
|---|---|
| Stories | FP-105 (the portfolio's SIM-3) |
| Status | Measured 17 Dec 2026 (`tools/same_seed.py`: about 1 s; `node tools/same_seed.mjs`: about 5 s) |
| Builds on | FP-ADR-0017 (the same results everywhere), FP-ADR-0027 (numbers for the engines are exact), FP-ADR-0036 (an environment on core's Clock), FP-53 (Windows' MuJoCo differs) |
| Decision | [FP-ADR-0041](../adr/0041-numbers-read-back-and-random-draws-come-from-exact-arithmetic.md) |

## The question

Run an environment on core's Clock with a seed. Does the same seed give the same episode, bit for bit, on Linux,
in the browser (Pyodide, the Python that runs inside a web page), on Windows and on macOS?

"Bit for bit" means the same numbers to the last binary digit, not "close". Replaying a run, or comparing two
learners, needs that.

## What is run

`tools/same_seed.py` makes a fingerprint of each run: the SHA-256 digest of every number it produced, cut to 16
hex digits. Two machines agree when the fingerprints agree.

| Run | What it does |
|---|---|
| world | 20 balls dropped into a box, 600 steps of `World.step()` |
| balance clock | the pole on a cart (`Balance`), seed 11, on **core's Clock**, 300 agent steps; actions from `random.Random(5)` |
| balance step | the same episode by `step()`, without the Clock: must equal "balance clock" |
| first observation | `reset(seed=11)`'s observation |
| learned | `cross_entropy(Balance(), generations=3, population=10, elite=3)`: the weights it learns |
| reach3d clock | the 3D arm (`Reach3D`, MuJoCo), seed 5, on core's Clock, 100 agent steps |

`tests/same_seed_reference.json` holds Linux's fingerprints. CI runs `tools/same_seed.py` on every machine in the
matrix (Linux, Windows, macOS; Python 3.12 and 3.13) against it. `node tools/same_seed.mjs` runs the same code in
Pyodide 314.0.8 under Node (V8, the JavaScript engine in Chrome), as part of `ci/run_checks.sh --browser`.

## What was found

**At first, Pyodide differed from Linux on every run**, 2D included. `--diverge` prints the first number that
differs in each run. The cause was the maths library: Linux uses glibc's, Pyodide uses musl's (as compiled by
Emscripten). IEEE 754 rounds `+ − × ÷` and `sqrt` the same everywhere, but not `sin`, `cos` or `atan2`.

20,000 inputs, glibc against Pyodide:

| Function | Inputs that differ | By at most |
|---|---|---|
| `sin` | 609 (3 %) | 1 ulp |
| `cos` | 581 (3 %) | 1 ulp |
| `atan2` | 3582 (18 %) | 1 ulp |
| `tanh` | 769 (4 %) | 3 ulp |
| `sqrt`, `hypot` | 0 | |

An *ulp* (unit in the last place) is the gap between a number and the next one a float can hold: about 2e-16 of
its size. One ulp, once, grows: a pole that is 1e-16 further over falls a little differently, and after a few
hundred steps the episode is a different episode.

Where those functions were on the path, and what changed (FP-ADR-0041):

| Where | Before | Now |
|---|---|---|
| reading a 2D body's angle | box2d-python's `math.atan2(s, c)` | `_exact.atan2` on the rotation's sine and cosine |
| making a 2D rotation | box2d-python's `math.cos`, `math.sin` | `_exact.cos_sin_radians` |
| environments' observations and kicks | `math.sin`, `cos`, `atan2` | `_exact` |
| a continuous action | `math.tanh` | `_exact.tanh` |
| a learner's random draws | `random.gauss` (uses `log`, `cos`, `sin`) | `_exact.gauss`: the same stream, the same order |
| 3D angles for the tools | `math.atan2`, `asin` | `_exact` |

The new functions are fdlibm's, Sun's freely distributable maths library, written in Python with `+ − × ÷` and
`sqrt` only. Our `atan2` differs from glibc on exactly the 3582 inputs that Pyodide does: it is what musl does, and
musl came from fdlibm.

**After the change:**

| Run | Linux | Pyodide |
|---|---|---|
| world | 4e5c00043a4a8682 | the same |
| balance clock | 4d8363be3c911d0a | the same |
| balance step | 4d8363be3c911d0a | the same |
| learned | 9e2192f897b4fe97 | the same |
| reach3d clock | 655bf520f08246f4 | **differs** |

- On core's Clock and by `step()`, the episode is the same: the Clock changes when steps happen, not what they do.
- No pinned result in the suite changed: 396 tests pass, as before. The functions agree with glibc almost always,
  and in the runs we pin the few differences did not change an outcome.

**The 3D run is bound to the machine.** Reach3D's observations first differ at agent step 11, and MuJoCo's own
state (positions and speeds) at physics step 24, by about 1e-16. After 100 agent steps the largest difference is
2.5e-12. Every number we hand to MuJoCo is exact (FP-ADR-0027), so the difference starts inside MuJoCo's C code,
which turns joint angles into rotations with the C library's `sin` and `cos`. We cannot replace those without
building our own MuJoCo. So a 3D episode replays exactly on the machine that made it (see the Windows note:
not even every Linux machine agrees); `tools/same_seed.py` lists it in `PLATFORM_BOUND`, reports a difference,
and does not fail.

## The Windows note

CI ran `tools/same_seed.py` on every machine in its matrix, Python 3.12 and 3.13 each (runs 49943266911 and
49944172837). The reference was made on Linux x86-64 with an Intel Xeon.

| Run | Linux, Intel (reference) | Windows x86-64 | macOS arm64 | Linux, AMD EPYC (GitHub) |
|---|---|---|---|---|
| world | 4e5c00043a4a8682 | the same | the same | the same |
| balance clock, balance step | 4d8363be3c911d0a | the same | the same | the same |
| learned | 9e2192f897b4fe97 | the same | the same | the same |
| reach3d clock | 655bf520f08246f4 | a9cd43b49960d8af | 2fff0415e6191af4 | a07da9b9cab1483a |

Each machine gave the same digests on both Python versions.

- **2D and learning are the same on Windows and macOS, bit for bit.** Box2D built with MSVC (the Microsoft
  compiler), with Clang for Apple's arm64 processors, with GCC and for WebAssembly gives the same bits, and the
  exact functions remove the C library from our side.
- **MuJoCo differs on Windows**, as FP-53 found for two of its three scenes, **and on macOS**, though FP-53's
  three short scenes agree there. Each is the same on both Python versions, so a 3D run replays exactly on the
  machine that made it, but not elsewhere.
- **MuJoCo also differs between two Linux x86-64 machines.** GitHub's runners and the machine that made the
  reference have the same glibc (2.39, Ubuntu) and differ in their processors (AMD EPYC against Intel Xeon).
  glibc picks its `sin` and `cos` at run time for the processor's features, and MuJoCo may too, so the
  difference may come from either. That was not narrowed down. So 3D runs are bound to the *machine*, not just the operating system. The test now checks what
  holds everywhere: a 3D run replays on the machine that runs it. Its digest against the reference is reported,
  not required.
- FP-53's three scenes still agree on Linux runners, macOS and Pyodide (`tests/test_same_everywhere.py`): short
  scenes can stay clear of the few inputs where the libraries differ; Reach3D's 100 agent steps do not.

## What is not claimed

- **Pyodide in a browser page.** The Pyodide run here is under Node, which uses the same WebAssembly engine as
  Chrome (V8). Firefox and Safari have their own engines. WebAssembly's arithmetic is specified to the bit, so they
  should agree, but this was not run.
- **Every environment.** Balance, a World and Reach3D are checked. The other environments use the same pieces
  (the adapter, `_exact`, the learners), but each is not fingerprinted.
- **Other learners.** `random_search` and `hill_climb` draw through `_exact.gauss` too; only `cross_entropy` is
  fingerprinted. PPO (FP-97, `tools/train_stand_ppo.py`, desktop only) uses its own libraries and is not covered.

**In short:** the same seed gives the same 2D episode and the same learned weights on Linux and in Pyodide, bit
for bit, on core's Clock or not. It took replacing the maths library's `sin`, `cos`, `atan2`, `tanh` and `log`
wherever they touch physics or learning. It holds on Windows and macOS too. MuJoCo's 3D runs stay bound to the
machine that made them, because MuJoCo calls the C library itself.
