# Sprint 7: hands on the 3D world in the browser

| | |
|---|---|
| Dates | 2026-12-16 |
| Goal | In the browser, as on the desktop: drag a shape to pick it up, drag empty space to look around, zoom; with a mouse or a finger |
| Capacity | 6 points |
| Status | closed |

## Stories

### FP-66: Pointer handling without FunGround (points: 2)

**As** a sketch author, **I want** one call that turns a pointer into picking, dragging, orbiting and zooming,
**so that** the same world can be handled on the desktop and in a browser worker.

**Acceptance criteria**
- [x] `world.handle_pointer(x, y, pressed, width, height, zoom=1.0)` works with no FunGround installed (test)
- [x] pressing on a free body and moving lifts it; pressing on nothing and moving turns the view; `zoom` moves the camera in or out (tests)
- [x] the desktop's `drag` and `look_with_mouse` share its code and behave as before (the existing tests)

**Design:** [DD-005](../design/DD-005-input-in-the-browser.md) · **ADRs:** [FP-ADR-0029](../adr/0029-input-crosses-to-the-worker-as-a-snapshot-with-each-tick.md) · **Status:** done

**Done notes:** tests first (`tests/test_pointer.py`, 3 tests, all failing), then `handle_pointer`. The moment of
pressing decides drag or look, as on the desktop. `ray_from_screen` takes the canvas size from `handle_pointer`
when there is no FunGround window. `look_with_mouse` and `handle_pointer` share `drag` and `_orbit_by`.

### FP-67: Pointer input from the page (points: 3)

**As** a learner in the browser, **I want** to grab and throw shapes and look around, with a mouse or on a phone,
**so that** the browser demo is something to play with, not only to watch.

**Acceptance criteria**
- [x] the page reads Pointer Events (mouse, touch, pen) and two-finger pinch, and sends a snapshot with each tick
- [x] checked in headless Chromium: a mouse drag on a box lifts it; a drag on empty space turns the camera; the wheel zooms; a touch drag (phone emulation) does the same
- [x] the page does not scroll or zoom itself while the world is being touched

**Design:** DD-005 · **ADRs:** FP-ADR-0029 · **Status:** done

**Done notes:** `tools/check_input.mjs` drives the page with real input in headless Chromium, using
`web/input_world.py` (one box). Results: a mouse drag lifted the box from 0.50 to 1.61 m; a drag on the floor
turned the camera by 77° and left the box where it was; two wheel notches brought the camera from 6.5 to 5.37 m
(1.1² closer); a touch drag on a phone-sized page (390 × 700, CDP touch events) lifted it to 1.32 m; a two-finger pinch spreading 3× brought the camera 3× closer (6.5 → 2.17 m)
without grabbing the box. The demo
check still passes at 44 fps. Added to `ci/run_checks.sh --browser`.

### FP-68: The guide covers input in the browser (points: 1)

**Acceptance criteria**
- [x] chapter 5's browser section and `web/README.md` say how to handle the pointer, and how a sketch can take it over

**Design:** none needed · **ADRs:** — · **Status:** done

## Review

- The goal is met. In the browser a mouse or a finger picks shapes up and turns the view, and the wheel or a
  pinch zooms. The code is the same Python as on the desktop. 167 tests pass; the browser checks pass.
- Not covered: keys in the browser, and real phones (FP-62). Touch and pinch were checked in emulation only.

## Retrospective

- **Keep:** a sketch's `status(world)` gives a browser check facts to test, not pixels. The input check reads
  heights and angles, so it needs no tolerance for anti-aliasing (the softening of edges) or GPU differences.
- **Change:** Playwright's touchscreen can only tap, so drags and pinches need raw CDP (Chrome DevTools
  Protocol) touch events. `check_input.mjs` shows how; reuse it for the next check that needs gestures.
