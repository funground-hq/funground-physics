# FP-ADR-0031: Live mesh messages carry their arrays as transferred buffers

| | |
|---|---|
| Status | Accepted |
| Date | 2026-12-16 |
| Sprint | 10 |
| Story / design | FP-76; [DD-007](../design/DD-007-core-scene-model-draft.md) §4 (draft); extends [FP-ADR-0022](0022-a-wire-format-for-the-3d-ir.md) |

**Context.**
- FP-ADR-0022 puts every array in the JSON as base64 text.
- For frames that is cheap: 2–10 KB, and `json.dumps` takes about 0.02 ms of a frame (Sprint 9).
- For a large mesh it is not. A printed part of 100,000 triangles is 1.8 MB of numbers, 2.4 MB as base64 text,
  turned into a string by Python, copied to the page and decoded there.
- Runtime Architecture §6.3 and §9 (core's direction) keep JSON for control and metadata.
- Coordination asked for this step (step 2), with frames left as they are.

**Decision.**
- Between the worker and the page only, a mesh message may name its arrays instead of carrying them:
  `"vertices": {"buffer": 0, "type": "f32"}`, `"triangles": {"buffer": 1, "type": "u32"}`.
- The worker sends the bytes beside the JSON, as *transferred* buffers: the page receives the memory itself,
  with no copy. Python builds them as `bytes` (`WireSender(binary=True)`, `take_buffers()`).
- Frame messages stay JSON with base64.
- Files, recordings and tests keep FP-ADR-0022's base64. The version stays 1: it is the same message, encoded
  two ways, and a test checks that the binary one, put back into base64, equals it exactly.
- The viewer reads both. `?binary=0` on the demo turns it off, for comparison.

**Consequences.** Measured in headless Chromium with Pyodide 314.0.8, for 99,224 triangles (median of 3 runs,
`tools/check_binary_meshes.mjs`):

| The tick that brings the mesh | base64 | binary |
|---|---|---|
| worker: making the messages | 37 ms | 18 ms |
| page: reading the messages and building the geometry | 297 ms | 117 ms |
| JSON sent | 2,369 KB | 1.4 KB (+ 1,776 KB of buffers, not copied) |
| round trip, from asking to drawing | 1,462 ms | 1,186 ms |

- Most of the round trip is MuJoCo compiling a hull of 50,000 points, not the messages.
- What is left of the page's 117 ms is three.js building the geometry and its normals.
- Frames are unchanged, so a run with small meshes behaves as before.

**Alternatives.**
- **Binary frames too:** they are 2–10 KB, and the text costs microseconds. Revisit with DD-007's static/dynamic
  split, where a frame shrinks to the transforms that changed.
- **A binary file format as well:** not needed yet. Files are rare and small, and base64 keeps them readable.
