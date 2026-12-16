# Sprint 7: hands on the 3D world in the browser

| | |
|---|---|
| Dates | 2026-12-16 |
| Goal | In the browser, as on the desktop: drag a shape to pick it up, drag empty space to look around, zoom; with a mouse or a finger |
| Capacity | 6 points |
| Status | in progress |

## Stories

### FP-66: Pointer handling without FunGround (points: 2)

**As** a sketch author, **I want** one call that turns a pointer into picking, dragging, orbiting and zooming,
**so that** the same world can be handled on the desktop and in a browser worker.

**Acceptance criteria**
- [ ] `world.handle_pointer(x, y, pressed, width, height, zoom=1.0)` works with no FunGround installed (test)
- [ ] pressing on a free body and moving lifts it; pressing on nothing and moving turns the view; `zoom` moves the camera in or out (tests)
- [ ] the desktop's `drag` and `look_with_mouse` share its code and behave as before (the existing tests)

**Design:** [DD-005](../design/DD-005-input-in-the-browser.md) · **ADRs:** [ADR-0029](../adr/0029-input-crosses-to-the-worker-as-a-snapshot-with-each-tick.md) · **Status:** planned

### FP-67: Pointer input from the page (points: 3)

**As** a learner in the browser, **I want** to grab and throw shapes and look around, with a mouse or on a phone,
**so that** the browser demo is something to play with, not only to watch.

**Acceptance criteria**
- [ ] the page reads Pointer Events (mouse, touch, pen) and two-finger pinch, and sends a snapshot with each tick
- [ ] checked in headless Chromium: a mouse drag on a box lifts it; a drag on empty space turns the camera; the wheel zooms; a touch drag (phone emulation) does the same
- [ ] the page does not scroll or zoom itself while the world is being touched

**Design:** DD-005 · **ADRs:** ADR-0029 · **Status:** planned

### FP-68: The guide covers input in the browser (points: 1)

**Acceptance criteria**
- [ ] chapter 5's browser section and `web/README.md` say how to handle the pointer, and how a sketch can take it over

**Design:** none needed · **ADRs:** — · **Status:** planned
