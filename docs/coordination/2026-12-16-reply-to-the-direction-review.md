# Physics' reply to the 16 Dec direction review

| | |
|---|---|
| To | coordination (for the maintainer) |
| Answers | Coordination review of 16 Dec, and Runtime Architecture §4, §6.3, §7.3, §8.3, §9 (lekhagar, branch `core-direction-16dec`, commit 7c72387) |
| Status | A reply, not a decision. No code changed because of it |

## In one paragraph

Nothing in the review **conflicts** with work already done. Runtime §8.3's "keep" list is what we built: adapters, the
fixed step, the worker, and the three.js viewer. Collision and display geometry are already apart (ADR-0025: a cup
collides as voxel pieces). The **ownership correction costs nothing now.** The scene description lives in our
package today (`funground_physics/three`: `Scene`, `Camera`, the wire format of ADR-0022). Moving it to core later is
about 3 points: core gets the module, and physics refers to scene objects by handle. On the **data plane** we
measured before answering. A frame's JSON is 2–10 KB (10–60 bodies) and `json.dumps` takes about 0.02 ms of 0.09–0.15
ms natively, so per-frame transforms gain little from typed arrays. Meshes are where it matters: a printable solid
with 100,000 triangles is about 1.8 MB of vertices and triangles (corrected, see the end), a third more as base64, then parsed as text. Binary mesh
resources first is about 3 points: a header plus transferable arrays, with JSON v1 kept for recordings and tests. The
**shared clock** fits Runtime §7.3 as we do it: our accumulator (ADR-0003: fixed 1/60 s steps, at most 8 catch-up)
becomes a client of core's clock, and RL already reads true, not interpolated, state. That is about 2 points, once
circuits drafts the clock. **What we would change first:**
1. the scene-model draft, held by the maintainer until more changes arrive;
2. binary mesh resources, measured with a real solid in Pyodide;
3. a check of our wheels and the public demo on Pyodide 314.0.8, the version circuits and Play use. Same ABI, so we
   expect no rebuild; 1 point.

## The numbers behind it

| Measured natively, this machine (budget world) | 10 bodies | 30 bodies | 60 bodies |
|---|---|---|---|
| a frame's messages, built and turned into JSON | 0.090 ms | 0.125 ms | 0.146 ms |
| of which `json.dumps` | 0.021 ms | 0.027 ms | 0.021 ms |
| a frame's JSON text | 2.2 KB | 5.2 KB | 9.6 KB |

In Pyodide the same work is about 0.7–0.9 ms a frame (FP-63, [wasm.md](../developer/wasm.md)), and the text part keeps
roughly the same share.

## Definition of done, in learner terms (Vision §5)

| Horizon | Physics' candidate | Label |
|---|---|---|
| 30-minute spark | open the public demo, drag and throw shapes, then change one line of `demo_world.py` (gravity, colours, what falls) | existing (demo, input: Sprints 3, 7); remixing in the browser: planned (needs Play, FP-50) |
| 3-hour exploration | a pinball table in 2D (example 08), or teach a balancer with RL (example 15) | existing on the desktop; in the browser: planned |
| cross-domain flagship | draw a profile → solid → drop it and watch it roll → print it | in progress: `world.mesh(collide="pieces")` takes a Manifold solid today (ADR-0025) |

## Still to do from earlier messages

- Rename ADR-0001…0029 to FP-ADR-0001…0029, at a sprint boundary.
- The scene-model draft. Its inputs are solids' note (orthographic camera as `fov = 0`, metres, shared vertices,
  colour per instance, a solid as a body) and Runtime §5.2.

## Correction (Sprint 9)

The paragraph first said "about 1.2 MB of vertices". A closed mesh has about half as many vertices as
triangles, so a 100,000-triangle solid is about 0.6 MB of vertices and 1.2 MB of triangles: 1.8 MB in all. The
conclusion (binary meshes first) is unchanged.
