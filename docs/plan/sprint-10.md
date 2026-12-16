# Sprint 10: a solid falls, and big meshes cross as binary

| | |
|---|---|
| Dates | 2026-12-16 |
| Goal | The flagship path's physics half: a solid from funground's solid library drops into a physics world with its exact mass and an honest label; and large meshes reach the page as typed arrays |
| Capacity | 5 points |
| Status | closed, **on branch `sprint-10`** (the maintainer is away; coordination asked for branches only and no change to the public site; FP-ADR-0028's push to main resumes when the maintainer is back) |

## Stories

### FP-75: A solid as a physics body (points: 2)

**As** a learner on the flagship path (profile → solid → drop it → print it), **I want** `world.mesh` to take a solid's
mesh resource as it is, with its exact mass, **so that** what falls weighs what I will print.

**Acceptance criteria**
- [x] `world.mesh` takes any object with `.vertices` and `.triangles` (solids' `MeshResource`), without importing
  funground_solid (solids' ask 1)
- [x] `world.mesh(..., volume=V)` makes the body's mass `density × 1000 × V` kg whatever it collides as: hull,
  voxel pieces or given pieces. The mass is shared among the collision shapes by their own volumes
- [x] `body.approximations` says, in one sentence each, how the body collides ("collides as 5 boxes made from a
  24-cell grid"), followed by the resource's own `approximations` when it has them (solids' ask 2; the honest model)
- [x] tests, with a stand-in resource of solids' exact shape; an integration example once funground's solid library
  is installable from its branch

**Design:** none needed (an argument and a property; solids' interface FS-S-001) · **ADRs:** — · **Status:** done

**Done notes:**
- **Ask 1:** `_as_mesh` takes anything with `.vertices` and `.triangles`.
- **Exact mass:** `world.mesh(..., volume=)` gives each collision shape a MuJoCo geom `mass`, in proportion to its
  own volume: box sizes, or `Mesh.volume` (new, by the divergence theorem) for given pieces. So the body weighs
  `density × 1000 × volume` whatever it collides as.
- **Ask 2:** `body.approximations` gives the collision sentence and then the resource's own.
- **Checked with solids' real code:** funground branch `fs-scene-resources` at 3a11f0f, used from a scratch
  copy and never installed. The key matches; a revolved PLA cup weighs 65.4 g, as `1.24 × volume` says; a steel
  ball dropped into the settled cup stays inside. That test skips when the library is not installed, as in CI.
  Example 20 runs that path end to end.
- **Found and fixed:** a free mesh that collides as its hull weighed neither its hull nor itself. MuJoCo 4.1
  still defaults to `LEGACY` mesh inertia, which gave the test cup 1.064 kg where its hull is 0.8 kg. Meshes
  now use `CONVEX`, which is exact for hulls and convex pieces. Recorded as
  [FP-ADR-0032](../adr/0032-a-mesh-weighs-its-convex-hull-or-its-given-volume.md), at coordination's request. The recorded 3D digests are unchanged: those
  scenes have no free mesh.

### FP-76: Large meshes cross to the page as typed arrays (points: 3)

**As** a learner with a big printed part in the browser, **I want** its mesh to reach the page fast, **so that** a
100,000-triangle solid appears without a pause.

**Acceptance criteria**
- [x] live (worker → page), a mesh message carries its vertices and triangles as transferred typed arrays; the rest
  of the message stays JSON. Frames stay JSON with base64, as measured (DD-007 §4; coordination's step 2)
- [x] files and tests keep v1's base64; both decode to the same numbers (test)
- [x] measured in Chromium with Pyodide for a 100,000-triangle mesh: worker time and page time, base64 against
  binary
- [x] the viewer reads both, so recordings and the viewer check are unchanged

**Design:** DD-007 §4 (the draft; this story changes only the live encoding of mesh messages, not the model) ·
**ADRs:** an FP-ADR for the live encoding, extending FP-ADR-0022 · **Status:** done

**Done notes:** [FP-ADR-0031](../adr/0031-live-mesh-messages-carry-their-arrays-as-transferred-buffers.md).
- A live mesh message names `{"buffer": i, "type": "f32"}`. The worker sends the bytes beside the JSON as
  transferred buffers; Pyodide turns Python `bytes` into a `Uint8Array` with its own memory, ready to transfer.
- Frames stay JSON. `tests/test_binary_meshes.py` checks that binary, put back into base64, equals the base64
  messages exactly, including a mesh added mid-run.
- For 99,224 triangles (median of 3 runs): the worker's messages take 37 → 18 ms, the page 297 → 117 ms, and
  the JSON 2,369 → 1.4 KB.
- The demo, input and viewer checks are unchanged and pass; the viewer still reads the recorded base64 stream.
- The public site is not republished; that waits for the maintainer.

## Also in this sprint

- **Clock review.** Coordination asked physics to review circuits' simulation clock draft. The review is
  [docs/coordination/2026-12-16-review-of-the-clock-draft.md](../coordination/2026-12-16-review-of-the-clock-draft.md),
  in comments only; it was written here because this session cannot push to lekhagar. To check one of its
  claims, a 3D test now confirms the same bits at 30, 60 and 144 fps.

## Waiting for the maintainer

| What | Recommended default | Learner rung it unlocks |
|---|---|---|
| merge `sprint-10` into `main` | merge when the review below is read; CI runs on the branch too | 3 days: profile → solid → drop → print (example 20) is the spine of the guided cross-capability project |
| republish the public site with FP-76 | republish after the merge; the site check runs first, as always | 30 minutes and 3 hours in the browser: big printed parts appear without a pause |
| DD-007 (core's scene model) | unchanged until core replies | 3 days and up: one scene shared by solids, physics and circuits |
| the clock draft (circuits') with physics' review | adopt with physics' three corrections | 3 days: a circuit's servo driving a physics joint |
| FP-62, real phones | someone with an Android phone and an iPhone opens the phone test and taps Report | 30 minutes on a phone: the budget learners can rely on |

## Review

- 2 of 2 stories, 5 points, on branch `sprint-10`; `main` and the public site are unchanged.
- **The physics half of the flagship path works with solids' real code:** a profile is revolved into a cup, the
  cup falls with its printed weight and says how it collides, a ball lands in it, and it saves as a 3MF file
  (example 20).
- A 100,000-triangle mesh reaches the page about 2.5× faster on the page and 2× faster in the worker.
- Found on the way: MuJoCo's default mesh inertia gave dented meshes a wrong mass. Fixed for every mesh body.

## Retrospective

- **Keep:** checking an interface against the other team's real code, not only against a stand-in. The
  stand-in test passed, but only the real code showed the solids' approximation labels reaching
  `body.approximations` word for word.
- **Keep:** a surprising number is a finding, not a test to loosen. The "wrong" hull mass was MuJoCo's LEGACY
  inertia, a real bug.
- **Change:** the site check's "pixels changed" had compared a blank picture with a drawn one since Sprint 8. It
  reported all 4,000 pixels changed and passed, until the timing shifted and it read two blank pictures. It now
  reads pictures with `?check=1`, as the demo check does, and fails on a blank picture or on "everything
  changed". A check that reports 100 % is as suspicious as one that reports 0.
- **Change:** my first try at the integration dropped a heavy ball onto a falling cup, and the cup tipped over.
  It looked like a physics bug. When a physics result looks wrong, check the setup first: let things settle
  before testing how they interact.
