# DD-006: The demo on a public page, and phones that measure themselves

| | |
|---|---|
| Stories | FP-70, FP-71, FP-62 |
| Status | Accepted |
| ADRs | [FP-ADR-0030](../adr/0030-the-demo-is-a-static-site-on-a-gh-pages-branch.md) |

## Problem

The phone budget (FP-41: 20 bodies at 60 fps, 40 at 30 fps) is an estimate. It assumes that a mid-range phone
runs the worker's Python 4× slower than this machine, because Chromium's CPU throttle does not slow Web
Workers. To measure it, a person with phones has to open the demo on them. Today that needs a local server,
an unpacked Pyodide and a wheel built from source.

## Goals and non-goals

- **Goals:**
  - the demo at a public address that a phone can open
  - a page that measures the phone and hands the numbers back with one tap
  - the exact files of the site checked here, in headless Chromium, before they are published
- **Non-goals:**
  - an automatic deploy from CI on every push (the MuJoCo wheel is built by hand, FP-ADR-0030 says why)
  - offline use, an installable app (a PWA)

## Options

**Where the page lives.**

| Option | For | Against |
|---|---|---|
| **GitHub Pages, from a `gh-pages` branch built here** | free; the same organisation; plain git push, which this project can already do | a person turns Pages on once; the site is rebuilt by hand |
| GitHub Pages, deployed by an Actions workflow | rebuilt on every push | the workflow needs the MuJoCo wheel from somewhere: a release (not uploadable from here) or the repository |
| A Claude artifact or another host | no settings | another place to look after; Pyodide and the wheel are 18 MB |

**Where Pyodide comes from.**

| Option | For | Against |
|---|---|---|
| **The six files the demo needs, copied into the site** | the published files are the checked files; nothing outside the site | 15 MB in the branch, replaced on each rebuild |
| The jsDelivr CDN | nothing to copy | cannot be reached from where it is checked; the page would depend on a third party |

## Design

```
tools/build_site.py ──▶ _site/
                         ├── index.html              links: the demo, the input demo, the phone test
                         ├── .nojekyll               serve files as they are
                         ├── NOTICE.md               what is redistributed, and its licence
                         ├── funground_physics.zip   made once (serve_web.py makes it per request)
                         ├── pyodide/                pyodide.mjs, pyodide.asm.mjs, pyodide.asm.wasm,
                         │                           python_stdlib.zip, pyodide-lock.json, numpy wheel
                         ├── wheels/                 the MuJoCo wheel
                         └── web/                    demo.html, phone_test.html, viewer.js, worker.js,
                                                     the sketches, node_modules/three (module + addons used)

tools/check_site.mjs: a plain static server on _site (no COOP/COEP headers, no zip route) + the demo check
git push of _site as the single commit of an orphan branch, gh-pages (force-pushed: it holds build output only)
```

The demo's defaults become relative (`../pyodide/`, `../wheels/…`, `../funground_physics.zip`). The local
server mounts the same paths at the root, so one page works in both places.

**The phone test page.** `web/phone_test.html` opens `demo.html?sketch=budget_world.py&bodies=N` in a frame
for N = 10, 30 and 60 in turn. The frame is on the same origin, so the page reads `demo` from it. After a
2-second settle it samples for 8 seconds: frames per second, the median and worst step, and the time to the
first frame. The demo keeps its recent step times in `demo.samples` for the median. The table also shows the
4× estimate made from this machine's numbers (wasm.md), and the device: the browser, `hardwareConcurrency`,
`deviceMemory` where the browser tells it, and the screen. **Copy** puts the results on the clipboard as
Markdown; **Report** opens a new GitHub issue with them filled in. Nothing is sent anywhere without a tap.

## Testing

| Criterion | Check |
|---|---|
| the site works as static files | `tools/check_site.mjs`: the demo check against `_site` behind a plain static server |
| the phone page fills in | `tools/check_site.mjs`: `phone_test.html?seconds=2` at a phone viewport; all three rows have numbers; the issue link carries them |
| relative defaults | the existing demo and input checks, unchanged, through `serve_web.py` |

## Risks and open questions

- **Safari's Web Workers and WebAssembly.** iPhones run every browser on Safari's engine, which this project
  has never tried. The phone page shows an error in the table if the demo fails, so a failure is a result too.
- **Memory.** Pyodide and numpy take about 100 MB. Old phones may reload the page. The phone page records
  `deviceMemory` where it can.
- **Pages must be switched on:** this session cannot change repository settings. (In the event GitHub switched
  Pages on by itself when the `gh-pages` branch first appeared.)

## Changes while building

| Story | Change | Why |
|---|---|---|
| FP-71 | The page measures the worker's cost per step (1/60 s), not per frame | A slow frame holds several steps; per step is what FP-41 estimated |
| FP-71 | Each run waits for the frame's `load` before reading `demo` | It read the previous run's world, which had stopped: 0 fps |
| FP-70 | `publish_site.sh` sets the author itself | The repository's git config names a different author |
| FP-70 | No setting needed: GitHub switched Pages on for the new `gh-pages` branch | Found when the "pages build and deployment" run appeared |

## In short

`tools/build_site.py` makes a static site of the demo with everything it needs, checked here as published, and
it goes to the `gh-pages` branch. A phone test page measures 10, 30 and 60 bodies and reports the numbers with
one tap, so FP-62 needs only a person, their phone and a link.
