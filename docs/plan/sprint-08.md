# Sprint 8: the demo on real phones

| | |
|---|---|
| Dates | 2026-12-16 |
| Goal | Anyone can open the 3D demo from a public link, and a phone can measure itself and report back, so the phone budget is measured instead of estimated |
| Capacity | 8 points |
| Status | open: FP-62 has Android (16 Dec), waits for an iPhone |

## Stories

### FP-70: The demo on a public page (points: 3)

**As** a learner with a phone, **I want** the demo at a public address, **so that** I can try it without
installing anything or running a server.

**Acceptance criteria**
- [x] `tools/build_site.py` builds a static site: the demo, its sketches, three.js, `funground_physics`, the
  wheels, and only the Pyodide files the demo needs
- [x] the site works from a plain static server, with no special headers and no zip route: checked in headless
  Chromium against the built folder (`tools/check_site.mjs`)
- [x] the site is pushed to the `gh-pages` branch, with the licences of what it redistributes
- [x] `demo.html`'s default addresses are relative, so the same page works locally and on the site

**Design:** [DD-006](../design/DD-006-the-demo-on-a-public-page.md) · **ADRs:** [FP-ADR-0030](../adr/0030-the-demo-is-a-static-site-on-a-gh-pages-branch.md) · **Status:** done

**Done notes:** `tools/build_site.py` makes 22 files, 21.4 MB. Pyodide needs only `pyodide.mjs`,
`pyodide.asm.mjs`, `pyodide.asm.wasm`, `python_stdlib.zip`, the lock file and numpy, out of a 364 MB
distribution. The site needs no special headers: `tools/check_site.mjs` serves it under `/funground-physics/`
from a 30-line Node server and fails on any request that leaves the site or fails. The demo's defaults are now
relative; the demo and input checks pass unchanged through `serve_web.py`. The repository's own git config
names a different author, so `publish_site.sh` sets the project's author itself. GitHub switched Pages on by
itself for the new branch. **Live at https://funground-hq.github.io/funground-physics/**, checked there in
headless Chromium at a phone's viewport: the demo's first frame in 6.2 s over the internet (4.2 s locally), the
phone test completes all three runs, no failed request. GitHub Pages serves `.wasm` as `application/wasm` and
the modules as JavaScript.

### FP-71: A phone test page that reports back (points: 2)

**As** a maintainer, **I want** one page that measures a phone and gives me the numbers, **so that** someone with
a phone can do FP-62 in two minutes, with no tools.

**Acceptance criteria**
- [x] `web/phone_test.html` runs the budget world at 10, 30 and 60 bodies, about 10 s each, and shows a table:
  frames per second, median and worst step time, load time
- [x] it records the device (browser, cores, memory if known, screen) and the 4× estimate to compare with
- [x] one button copies the results; another opens a pre-filled GitHub issue
- [x] checked in headless Chromium at a phone's viewport (the table fills in, the issue link carries the results)

**Design:** DD-006 · **ADRs:** — · **Status:** done

**Done notes:** `web/phone_test.html` measures the worker's cost of 1/60 s of the world (one step plus its
messages), the same quantity as FP-41's estimate. Time per *frame* would not do: at a low frame rate a frame
holds several steps. Each run loads `demo.html` in a frame on the same origin and reads `demo` from it. In
headless Chromium at a phone's viewport: 2.2, 3.8 and 6.0 ms at 10, 30 and 60 bodies, close to wasm.md's
1.7, 2.9 and 6.5 ms for this machine. (The frame rate there, about 28, is the software GPU, not the page.)

### FP-62: Measure the browser demo on real phones (points: 2)

**As** a maintainer, **I want** numbers from a mid-range Android phone and an iPhone, **so that** the phone budget
(20 bodies at 60 fps, 40 at 30 fps; FP-41) is a measurement, not an estimate.

**Acceptance criteria**
- [ ] results from at least one Android phone and one iPhone, recorded in `docs/developer/wasm.md` (Android done, 16 Dec: a Nokia 5.x; iPhone to come)
- [x] the 4× estimate confirmed or corrected; the guide's body budget updated if it changes

**Design:** none needed · **ADRs:** — · **Status:** in progress: Android measured, iPhone to come

**Done notes (Android):** the maintainer ran the phone test on a Nokia 5.x (Android 10, 4 GB, Chrome 143). The
worker takes 12.7, 16.0 and 30.2 ms a step at 10, 30 and 60 bodies: about 5× this machine, not 4×. A fixed 9 ms
a step dominates small worlds. The budget on a budget phone is about 10 bodies smooth and up to 30 in real time.
The learner guide now says 10. Details are in [wasm.md](../developer/wasm.md).

### FP-53: The same 3D state on every operating system (points: 1)

**As** a maintainer, **I want** CI to check the 3D state digest on Windows, macOS and Linux, **so that** we know
whether MuJoCo's own arithmetic (FP-ADR-0027's remaining risk) gives the same bits everywhere.

**Acceptance criteria**
- [x] a test runs the three Pyodide check scenes natively and compares them with the recorded digests
- [x] CI runs it on all three operating systems; the result is recorded here, whichever it is

**Design:** none needed · **ADRs:** [FP-ADR-0027](../adr/0027-numbers-for-the-engines-come-from-exact-arithmetic.md) · **Status:** done

**Done notes:** `tests/test_same_everywhere.py`. **Result: Windows differs.** Linux x86_64, macOS arm64 and
Pyodide give the same three digests. On Windows the falling-shapes and add-and-remove scenes differ (the cup
matches), the same on Python 3.12 and 3.13. Our rotations are exact (FP-ADR-0027), so the difference is inside
MuJoCo as built for Windows. The test keeps Windows' own digests, so every platform is still checked against
itself. Recorded in FP-ADR-0027; FP-64 now carries the follow-up (2 points).

## Review

- 3 of 4 stories done, 6 of 8 points. The demo is public, and a phone measures itself with one tap. FP-62 needs
  a person with an Android phone and an iPhone to open `web/phone_test.html` on the site and tap **Report**.
  The sprint closes when those results are in `docs/developer/wasm.md`.
- FP-53 found a real difference: MuJoCo on Windows does not give the same bits as on Linux, macOS and in the
  browser. Recorded in FP-ADR-0027; FP-64 follows it up.

## Retrospective

- **Keep:** checking the exact files that get published, behind the plainest server (`check_site.mjs`). It
  showed the site needs no special headers, and it caught the phone page reading a stale frame.
- **Keep:** a test whose docstring says what to do when it fails. FP-53 failed on Windows, and the test said
  "record it, don't change the digests", so it was recorded.
- **Change:** this repository's local git config named a different author. Every commit sets the author
  explicitly, and now `publish_site.sh` does too. Check `git config user.name` at the start of each sprint.
