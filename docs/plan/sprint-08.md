# Sprint 8: the demo on real phones

| | |
|---|---|
| Dates | 2026-12-16 |
| Goal | Anyone can open the 3D demo from a public link, and a phone can measure itself and report back, so the phone budget is measured instead of estimated |
| Capacity | 8 points |
| Status | in progress |

## Stories

### FP-70: The demo on a public page (points: 3)

**As** a learner with a phone, **I want** the demo at a public address, **so that** I can try it without
installing anything or running a server.

**Acceptance criteria**
- [ ] `tools/build_site.py` builds a static site: the demo, its sketches, three.js, `funground_physics`, the
  wheels, and only the Pyodide files the demo needs
- [ ] the site works from a plain static server, with no special headers and no zip route: checked in headless
  Chromium against the built folder (`tools/check_site.mjs`)
- [ ] the site is pushed to the `gh-pages` branch, with the licences of what it redistributes
- [ ] `demo.html`'s default addresses are relative, so the same page works locally and on the site

**Design:** [DD-006](../design/DD-006-the-demo-on-a-public-page.md) · **ADRs:** [ADR-0030](../adr/0030-the-demo-is-a-static-site-on-a-gh-pages-branch.md) · **Status:** planned

### FP-71: A phone test page that reports back (points: 2)

**As** a maintainer, **I want** one page that measures a phone and gives me the numbers, **so that** someone with
a phone can do FP-62 in two minutes, with no tools.

**Acceptance criteria**
- [ ] `web/phone_test.html` runs the budget world at 10, 30 and 60 bodies, about 10 s each, and shows a table:
  frames per second, median and worst step time, load time
- [ ] it records the device (browser, cores, memory if known, screen) and the 4× estimate to compare with
- [ ] one button copies the results; another opens a pre-filled GitHub issue
- [ ] checked in headless Chromium at a phone's viewport (the table fills in, the issue link carries the results)

**Design:** DD-006 · **ADRs:** — · **Status:** planned

### FP-62: Measure the browser demo on real phones (points: 2)

**As** a maintainer, **I want** numbers from a mid-range Android phone and an iPhone, **so that** the phone budget
(20 bodies at 60 fps, 40 at 30 fps; FP-41) is a measurement, not an estimate.

**Acceptance criteria**
- [ ] results from at least one Android phone and one iPhone, recorded in `docs/developer/wasm.md`
- [ ] the 4× estimate confirmed or corrected; the guide's body budget updated if it changes

**Design:** none needed · **ADRs:** — · **Status:** planned (needs a person with the phones; FP-70 and FP-71
make it a matter of opening a link)

### FP-53: The same 3D state on every operating system (points: 1)

**As** a maintainer, **I want** CI to check the 3D state digest on Windows, macOS and Linux, **so that** we know
whether MuJoCo's own arithmetic (ADR-0027's remaining risk) gives the same bits everywhere.

**Acceptance criteria**
- [ ] a test runs the three Pyodide check scenes natively and compares them with the recorded digests
- [ ] CI runs it on all three operating systems; the result is recorded here, whichever it is

**Design:** none needed · **ADRs:** [ADR-0027](../adr/0027-numbers-for-the-engines-come-from-exact-arithmetic.md) · **Status:** planned
