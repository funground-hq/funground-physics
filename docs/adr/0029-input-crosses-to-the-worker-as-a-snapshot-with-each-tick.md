# FP-ADR-0029: Input crosses to the worker as a snapshot with each tick

| | |
|---|---|
| Status | Accepted |
| Date | 2026-12-16 |
| Sprint | 7 |
| Story / design | FP-66, FP-67, [DD-005](../design/DD-005-input-in-the-browser.md) |

**Context.**
- In the browser, the page has the pointer and the worker has the world (FP-ADR-0023).
- The page already asks for each frame with a `tick` message, one at a time (the pull protocol).
- A phone can fire dozens of pointer events between two frames.

**Decision.**
- The page keeps the pointer's **state** and sends a snapshot of it inside each `tick`: position, pressed, the
  canvas size, and the zoom since the last tick.
- The worker applies it just before the sketch's update, with `world.handle_pointer`, or with the sketch's own
  `pointer(world, ...)` if it has one.
- Pointer events are never queued as messages of their own.

**Consequences.**
- No new message types, and no queue. Input is at most one frame old when it is used.
- Moves between two ticks are merged into one. Dragging and looking only need the latest position.
- Clicks shorter than a frame could be lost. When a sketch needs clicks, the snapshot will carry a count of the
  presses since the last tick, and keys likewise.

**Alternatives.**
- **One message per event:** more messages than frames on a phone, and Python would have to replay or drop
  them.
- **Picking on the page with three.js:** two places would know where bodies are, and the drag force needs the
  physics state anyway.
