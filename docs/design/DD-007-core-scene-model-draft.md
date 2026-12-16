# DD-007: The FunGround scene model, draft 0 (for core)

| | |
|---|---|
| Stories | FP-73 |
| Status | **Draft for core, not accepted.** Core (funground and funground-web) owns the scene model and decides; physics drafts; solids and circuits review. No format or code changes until core decides |
| Inputs | wire format v1 ([FP-ADR-0008](../adr/0008-the-3d-scene-ir.md), [FP-ADR-0022](../adr/0022-a-wire-format-for-the-3d-ir.md)); solids' note `FS_Solids_and_the_3D_IR_Note.md` (lekhagar, commit 1e7ec9e); Runtime Architecture §4, §5.2, §5.3, §6.3, §7.3, §9 (lekhagar `core-direction-16dec`, commit 7c72387); [physics' reply](../coordination/2026-12-16-reply-to-the-direction-review.md) |
| Later | if accepted: a core ADR (the format), and FP stories to move physics onto it |

## Problem

Today's 3D IR (v1) belongs to physics. It is **immediate**: every frame restates every instance in full (23
numbers each: mesh, pose, scale, colour, id, layer, outline). Meshes are the only thing kept between frames, and
nothing is ever released. That was right for one producer, but it falls short of Runtime §5.2 once solids, circuits
and physics share one scene:

- **No identity or lifecycle.** An object exists only while a frame names it. Nothing says "created", "changed"
  or "removed", so the page cannot tell picking or selection which object something is.
- **Static and dynamic data travel together.** Colour, mesh and outline are resent every frame, although only
  poses change. That is also why v1 frames are JSON: they carry everything.
- **No references to domain objects.** A renderer cannot say "this is solid S, body 17, part R1".
- **Meshes are never freed.** A long session that makes many solids keeps them all.

## Goals and non-goals

- **Goals:**
  - one retained model for 3D, with stable identity, a lifecycle, transforms, mesh resources, cameras, lights,
    visibility and interaction metadata, and extension references to physics, geometry and circuits (§5.2)
  - static changes on the control plane, as small JSON messages; large and frequent numbers on the data plane,
    as typed arrays (§6.3, §9)
  - every point of solids' note answered
  - a migration from v1 that keeps every current viewer, recording and test working
- **Non-goals (for this draft):**
  - 2D: it shares the ideas (identity, resources, lifecycle), but painter's order is its own model (§5.2)
  - materials beyond one colour; textures; animation curves
  - choosing glTF or USD as the runtime format. glTF is for export; the model borrows its conventions
    (quaternion order, metres, right-handed) so export is a mapping, not a translation

## The model

```
 Scene (owned by core)
 ├── resources    content-keyed, immutable, reference-counted
 │     mesh   key → vertices float32 ×3 (shared, not split per face), triangles uint32 ×3
 ├── nodes        stable uint32 handles, created / changed / removed
 │     node   id, parent, local transform, mesh key, colour, visible, pickable, layer, outline, ext {…}
 │     camera node: eye/target/up, fov (0 = orthographic)      light node: direction, ambient
 └── overlays     per frame, not kept: segments (lines), shadow blobs, labels
 Clock: each frame carries the simulation step and time (from core's shared clock, drafted by circuits)
```

### 1. Conventions

| | Value | Note |
|---|---|---|
| Length | **metres** | solids' adapter divides millimetres by 1000. float32 keeps about 0.03 µm on a 240 mm model. Print files are written from the solid's own float64 mesh, never from the scene |
| Axes | **x right, y away (north), z up**, right-handed | as v1, physics and solids. glTF is y up: an exporter turns −90° about x |
| Rotation | **quaternion (x, y, z, w)**, unit | glTF's and three.js's order. v1's 3×3 matrix maps one to one |
| Angles | radians, except `fov` in degrees | `fov` as v1 and three.js |
| Colour | sRGB, 0..1, straight (not premultiplied) alpha | as v1 |
| Time | seconds of **simulation** time, and the step number | not wall-clock time (§7.3) |
| Triangles | counter-clockwise from outside | as manifold3d and MuJoCo |

### 2. Resources

- **A mesh is immutable and named by its content.** The key is a hash of the float32 vertices and uint32 triangles,
  as v1 (16 hex characters of sha1). The same solid made twice is sent once.
- **Shared vertices are kept, never split per face.** The renderer chooses smooth or crease shading (today a 30°
  crease in three.js, 35° in solids' renderer). This answers solids' point 5.
- **Lifecycle:**
  - `mesh.define` is sent once per receiver;
  - the scene counts the nodes that name each mesh;
  - **`mesh.release`** is sent when the count falls to zero and the producer says it will not reuse the mesh.
  - New: v1 never frees a mesh.
- **Collision geometry is a resource too, never mixed with display geometry** (§5.3). A node's
  `ext.physics.collision` may name the mesh keys of its collision pieces (ADR-0025's boxes, a hull). A debug
  view shows them by adding overlay nodes; the display mesh is untouched.

### 3. Nodes: identity and lifecycle

- **A node id is a uint32, unique in its scene, and never reused within a session.** Core's scene hands ids out.
  A producer asks for one and keeps its own map (physics: body → node). 0 is the root.
- **Lifecycle messages** (control plane):

| Message | Carries | When |
|---|---|---|
| `node.add` | id, parent, kind (`mesh`, `camera`, `light`, `group`), every static field, the first transform | a body, solid or part appears |
| `node.set` | id and only the fields that changed | a colour, visibility, mesh or parent changes |
| `node.remove` | id (its children go too) | the object is gone. The mesh it named may then be released |

- **Static fields:** `mesh` (a key), `color`, `visible`, `pickable`, `layer` (0 is the floor, drawn first, as v1),
  `outline`, `scale` (3), `name` (for people and debugging), and `ext`.
- **Hierarchy:** `parent` and a **local** transform. Physics sends world poses under the root (MuJoCo computes
  them). Solids' assemblies and a circuit board in 3D can group parts. A renderer only multiplies down the tree.

### 4. Static versus dynamic: the data plane

**Transforms are the only thing a frame must carry.** One frame message is:

```
 header (JSON, control plane):
   {"v": 2, "type": "frame", "step": 1234, "time": 20.57,
    "transforms": {"count": N, "layout": "id:u32, position:f32x3, rotation:f32x4"},
    "overlays": {…small, see 6…}}
 data (typed arrays, transferred, not copied, between worker and page):
   ids        Uint32Array(N)
   transforms Float32Array(N × 7)       only the nodes that moved since the last frame
```

- **Only the nodes that moved are sent.** Resting bodies cost nothing. A late-joining receiver, or a recording,
  starts from **`scene.snapshot`**: every resource key, node and transform, in the same messages.
- **Size, today against draft 0.** For 30 moving bodies, v1 sends about 5.2 KB of JSON a frame (23 numbers per
  instance, as base64). Draft 0 sends 30 × 32 bytes = 0.96 KB of arrays and about 0.1 KB of header. Resting
  bodies are left out.
- **Measured cost of v1's text** (physics' reply): `json.dumps` is about 0.02 ms of a 0.09–0.15 ms frame natively.
  So for frames the gain is mostly size and the static/dynamic split, not speed. **For meshes, binary matters:** a
  closed 100,000-triangle solid has about 50,000 vertices: 0.6 MB of vertices and 1.2 MB of triangles, 1.8 MB
  in all, a third more as base64, then parsed
  as text on the page. `mesh.define` therefore carries its vertices and triangles as transferred typed arrays.
- **One model, two encodings:**
  - **live** (worker ↔ page): JSON headers and transferred typed arrays;
  - **file** (recordings, tests, other hosts): the same messages with each array as base64, exactly v1's way.
  - Both decode to the same scene, which a test checks, as `WireSender` and `to_wire` are checked today.

### 5. Cameras and lights

- **A camera** is a node: `eye`, `target`, `up` (default +z), `fov` in degrees.
  - **`fov = 0` means orthographic** (solids' point 2). Then `height` gives the view's height in metres. If
    `height` is left out, the renderer fits the view to the visible meshes' bounds, as solids proposes. Plans,
    elevations and isometric views need nothing more.
  - **No second camera type** (solids' point 3). Turn, tilt and distance are a way to *make* a camera:
    `eye = target + distance × (cos tilt cos turn, cos tilt sin turn, sin tilt)`, `up = +z`. That is v1's `View`
    in physics and solids' API in solids; the adapters do it, and the scene sees eye and target.
  - **One active camera per view** (`scene.view` names the node). Several are allowed: a plan and a perspective
    of the same scene.
- **A light** is a node: `direction` (the way light travels) and `ambient`, as v1, and as solids' `sun`.
  More kinds (point, spot) are not proposed yet.

### 6. Overlays: drawn this frame, not kept

Some things belong to a frame, not to the scene: **segments** (lines with a pixel width, for joints, rays, forces,
v1's 11 numbers), **shadow blobs** (for renderers without shadow maps, v1's 5 numbers), and later **labels**
(text at a 3D point: a circuit's voltage, a body's speed). They stay immediate, as in v1, with typed arrays when
large. A renderer that can draw real shadows ignores blobs (solids' note: shadow maps are computed from meshes
and light).

### 7. Extension references

`ext` is a small dictionary of **references, never copies** (Runtime §4, §13 phase 2). Only its owner reads each
entry; the renderer ignores it.

```
 "ext": {"physics": {"body": 17, "kind": "free", "collision": ["c3f…", "9ab…"]},
         "solid":   {"id": "lid", "key": "71e…", "fidelity": "exact"},
         "circuit": {"part": "R1", "net": "VCC"}}
```

- **Picking:** the page reports the node id under the pointer. Core finds the owner through `ext`.
  - Physics' drag (FP-ADR-0029) works this way.
  - A click on a resistor reaches the circuit.
- **Honest model** (coordination's third contract): an owner may label fidelity in `ext` (`"collision": "voxel
  pieces"`, `"fidelity": "simplified"`), so a view can say "this cup collides as 5 boxes".

### 8. Time

- Each frame names the **simulation step and time** it shows, from core's shared clock (drafted by circuits;
  physics' fixed 1/60 s steps with at most 8 catch-up steps, FP-ADR-0003, become a client of it).
- **Open question for core:** today physics blends the last two steps in Python before sending (FP-ADR-0021).
  Runtime §7.3 lets the renderer interpolate. If frames also carried the previous step's transforms, the page
  could blend on its own clock: smoother on a 120 Hz phone, at about twice the frame size. RL never sees either; it
  reads true state.

### 9. Errors and versions

- Every message carries `v`. This draft is **v2**. A receiver ignores unknown fields and refuses an unknown `v`.
- Errors that can happen, and what happens:
  - **a `node.set` or `node.remove` for an unknown id:** ignored and counted. That is a producer bug; the count
    shows in the debug panel (§10).
  - **a node naming an undefined mesh:** the receiver asks for a `scene.snapshot`.
  - **a version mismatch:** refused, with a message naming both versions.

## Solids' note, point by point

| Solids asked | Draft 0 |
|---|---|
| 1. metres; the adapter divides mm by 1000; print from float64 | Yes, as §1. |
| 2. `fov = 0` is orthographic, fitted to bounds | Yes, plus an optional `height` so a plan can keep a fixed scale (1:100) between views |
| 3. turn and tilt only to make a camera; up = +z | Yes, as §5 |
| 4. static meshes sent once | Yes, and now **released** when no longer used (§2) |
| 5. shared vertices kept | Yes, as §2; shading angle is the renderer's choice |
| 6. no materials yet; per instance later | Yes: `color` is per node; a future `material` will be a node field naming a resource |
| a solid as a body: `world.mesh(...)`, mass from `volume / 1e9` | Physics' API, not the scene's. Agreed: a `volume=` argument to `world.mesh` is a small FP story once a solid arrives that way |

## From v1 to v2

| v1 (physics, today) | v2 (draft 0) |
|---|---|
| `Scene.meshes`, sent once by key | `mesh.define`, also `mesh.release`; arrays transferred live |
| an `Instance` per frame, 23 numbers | a node: `node.add` once, then transforms only (7 numbers) when it moves |
| `Instance.id` (a body index) | a node id from core, and `ext.physics.body` |
| 3×3 rotation, row-major | quaternion (x, y, z, w) |
| `Camera` per frame | a camera node; `fov = 0` orthographic |
| `Light` per frame | a light node |
| `Segment`, `Shadow` | overlays, per frame, as now |
| JSON + base64 everywhere | JSON headers + typed arrays live; base64 only in files |

**Migration, estimated (physics' part):**
1. A v2 producer next to v1, both made from the same world tables (`_draw_arrays`); the viewer reads both. About
   3 points.
2. Binary meshes live, measured with a real solid in Pyodide. About 2 points (included in the 3 of the reply).
3. Move the model's module from `funground_physics.three` to core, with physics importing it. About 3 points, when
   core has a place for it.

v1 stays readable for as long as recordings exist (`web/check/stream.json`).

## Testing (when built)

| Criterion | Check |
|---|---|
| one model, two encodings | live and file encodings of a run decode to the same scene, byte for byte |
| snapshot | a receiver that starts at frame 100 from a snapshot draws what one that saw every frame draws |
| lifecycle | add, change and remove 100 bodies; no node or mesh is left behind (released counts) |
| v1 parity | a v1 and a v2 receiver draw the same pixels for `web/check/stream.json`'s scene |
| size and time | frame and mesh sizes and costs, natively and in Pyodide, against v1's |

## Open questions for core and reviewers

1. **Who hands out node ids?** This draft says core's scene. Is a per-producer range simpler for Play's first version?
2. **Interpolation:** in Python (today) or in the renderer (one more transform per moving node)? See §8.
3. **Hierarchy depth:** is `parent` needed in core's first version, or only for solids' assemblies later?
4. **Labels** (text at a 3D point) as overlays: does circuits need them first?
5. **Orthographic `height`:** keep it optional with fit-to-bounds as the default (solids' proposal), or require it?

## In short

The draft keeps v1's strengths: meshes named by content and sent once, metres, z up, a renderer that knows no
physics. It adds what a shared scene needs:
- stable node ids with add, change and remove;
- static fields sent only when they change;
- moving transforms as typed arrays, with base64 left for files;
- meshes that can be released;
- references from a node to its physics body, solid or circuit part.

Every point of solids' note is accepted, two with small additions: a fixed-scale orthographic height, and mesh
release. Nothing changes until core decides.
