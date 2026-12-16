# DD-005: Input in the browser: picking, dragging and looking around

| | |
|---|---|
| Stories | FP-66, FP-67, FP-68 |
| Status | Accepted |
| ADRs | [FP-ADR-0029](../adr/0029-input-crosses-to-the-worker-as-a-snapshot-with-each-tick.md) |

## Problem

The browser demo can only be watched. On the desktop, `world.drag(f.mouse_x, f.mouse_y, f.is_mouse_pressed)`
and `world.look_with_mouse()` let a learner pick shapes up and look around. Both read FunGround's mouse and canvas
size, and the browser worker has no FunGround (FP-ADR-0024). The page, which has the pointer, has no physics.

## Goals and non-goals

- **Goals:**
  - drag a shape to lift and throw it; drag empty space to turn the view; zoom with the wheel or a pinch
  - mouse, touch and pen alike
  - the same Python on the desktop and in the browser
- **Non-goals:**
  - keyboard input for sketches (later; the same snapshot can carry keys)
  - more than one body held at once (multi-touch dragging)

## Options

**How input crosses from the page to the worker.**

| Option | For | Against |
|---|---|---|
| **A snapshot of the pointer with each tick** (position, pressed, canvas size, zoom since the last tick) | no new messages; input arrives exactly when a step is about to run; nothing queues up | pointer moves between ticks are merged: fine for dragging and looking, which only need where the pointer is now |
| Every event as its own message | nothing merged | dozens of messages a frame on a phone; Python would replay them between steps, or drop them |
| Raycast on the page (three.js), send "body N picked" | picking with the drawn meshes | two places know about bodies; the page would need the physics state to compute a drag force |

**Where the pointer logic lives.** In Python, `World.handle_pointer`. The desktop's `drag` and
`look_with_mouse` become thin callers of the same code, so the two behave alike.

## Design

```
 page                                                        worker
 pointerdown / move / up  ─┐
 wheel, two-finger pinch   ├─▶ pointer state ──▶ {tick, seconds, pointer: {x, y, pressed, width, height, zoom}}
 (touch-action: none)      ┘   (zoom reset after each tick)          │
                                                                     ▼
                                     sketch.pointer(world, **pointer) if the sketch has one, else
                                     world.handle_pointer(**pointer)
                                       pressed on a free body ─▶ drag it (the desktop's spring, FP-ADR-0013 thrust)
                                       pressed on nothing     ─▶ orbit by the movement since the last tick
                                       zoom ≠ 1               ─▶ view.zoom(zoom)
                                     then sketch.update(world, seconds)
```

- **Units.** `x` and `y` are CSS pixels from the canvas's top left, and `width` and `height` are the canvas's
  CSS size. The camera's projection is worked out from them (`View(camera, width, height)`), so a click lands on
  what is drawn under it. three.js and our projection use the same vertical field of view.
- **What "pressed on nothing" means.** The pick happens at the moment of pressing. Once a drag of the view has
  begun, moving over a body does not pick it up.
- **Zoom.** `zoom` is the factor since the last tick: a wheel notch is 1.1 or 1/1.1, and a pinch is the ratio
  of the two fingers' distance now to their distance at the last tick. Above 1 moves the camera closer.
- **Two fingers.** While two pointers are down, there is no dragging or orbiting, only the pinch.
- **The page itself.** `touch-action: none` on the canvas, so a drag does not scroll the page, and a pinch does not
  zoom it.

## Testing

| Criterion | Check |
|---|---|
| no FunGround | `test_handle_pointer_without_funground` (FunGround hidden in a subprocess) |
| lift, orbit, zoom | `test_handle_pointer_lifts_a_body`, `test_handle_pointer_turns_and_zooms_the_view` |
| desktop unchanged | the existing drag test |
| the page | `tools/check_input.mjs` with `web/input_world.py`: mouse drag on the box (it rises), on empty space (the camera turns), the wheel (it moves closer), and a touch drag in phone emulation |

## Risks and open questions

- **Latency.** The pointer is applied on the next tick, at most a frame later. At 40–60 fps that is
  unnoticeable for dragging.
- **The projection must match three.js's.** Both use the frame's camera and vertical field of view. The check
  presses on a body's projected centre and expects that body.

## Changes while building

| Story | Change | Why |
|---|---|---|
| FP-67 | After a pinch, the last finger does nothing until it lifts | Lifting one of two fingers looked like a new press and grabbed whatever was under the other |
| FP-67 | Sketches may define `status(world)`, kept by the page as `demo.status` | The input check needs facts (heights, angles), not pixels |
| FP-67 | `Viewer.instances()` decodes instance positions; `demo.viewer` is exposed, not enumerable | The check must find the box on screen; not enumerable so `demo` still copies out as plain data |

## In short

The page sends where the pointer is with each tick it already asks for. Python's `world.handle_pointer` turns that
into picking, dragging, orbiting and zooming, and the desktop uses the same code. Mouse, touch and pinch work alike.
