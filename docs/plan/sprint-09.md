# Sprint 9: one family of records, and a first draft of the core scene model

| | |
|---|---|
| Dates | 2026-12-16 |
| Goal | Answer the 16 Dec direction (lekhagar `core-direction-16dec`; coordination review): our records named FP- throughout, the first draft of core's scene model for review, and one Pyodide version with Play |
| Capacity | 5 points |
| Status | closed (Sprint 8 stays open only for FP-62, the phone results) |

## Stories

### FP-72: Decision records named FP-ADR (points: 1)

**As** a reader of the organisation's records, **I want** physics' decision records named FP-ADR-NNNN, **so that**
they are never confused with FunGround core's ADR-001…010.

**Acceptance criteria**
- [x] files, titles and the index say FP-ADR-0001…0029 (and 0030); every link and mention in docs, code and tests
  follows; the link check passes
- [x] the process page says new records are FP-ADR; past sprint pages keep their meaning (links still work)

**Design:** none needed · **ADRs:** — · **Status:** done

**Done notes:** 208 mentions in 82 files, by one pattern (`ADR-NNNN` not already after `FP-`). The files keep
their names, so links from elsewhere (lekhagar, messages already sent) still work. Left as written: this plan
and the dated letters in `docs/coordination/`, which quote the old names. 168 tests and the link check pass.

### FP-73: A first draft of core's scene model (points: 3)

**As** core's owners, **I want** a first draft of the scene model, written by the workstream with a working one,
**so that** physics, solids and circuits can agree on one before anyone changes a format.

**Acceptance criteria**
- [x] a design note covers identity, lifecycle, transforms, units (z up, metres), mesh resources, static and
  dynamic updates, cameras, and extension references to physics, geometry and circuits (Runtime §5.2, §9)
- [x] it starts from wire format v1 (FP-ADR-0022) and answers each point of solids' note
- [x] it separates the control plane (JSON) from the data plane (typed arrays), with the measured costs
- [x] it is marked a draft for core: no format or code change until core decides; sent to coordination and solids
  as a link

**Design:** DD-007 (the draft itself) · **ADRs:** none until core decides · **Status:** done (the draft; the decision is core's)

**Done notes:** [DD-007](../design/DD-007-core-scene-model-draft.md), draft 0. The model is retained:
- stable node ids with add, set and remove;
- content-keyed meshes that can now be released;
- static fields sent only when they change;
- moving transforms as typed arrays (7 numbers a node, against v1's 23 as base64);
- cameras with `fov = 0` as orthographic;
- references from a node to physics, solid and circuit objects.

Every point of solids' note is answered. Sent to coordination, for solids and circuits, as a link. While
writing it, an error was found in the earlier reply: a closed 100,000-triangle mesh is 0.6 MB of vertices plus
1.2 MB of triangles, not 1.2 MB of vertices. It is corrected in both documents, and the correction was sent.

### FP-74: The same Pyodide as Play (points: 1)

**As** Play's maintainers, **I want** physics checked on Pyodide 314.0.8, **so that** one Play release loads
physics, solids and circuits on one Pyodide.

**Acceptance criteria**
- [x] the 2D and 3D Pyodide checks and the site check pass on 314.0.8 with the wheels built for 314.0.7 (same
  ABI, 2026_0), or the rebuild needed is named
- [x] `wasm/versions.env` and the public site move to 314.0.8 if they pass

**Design:** none needed · **ADRs:** — · **Status:** done

**Done notes:** every check in `ci/run_checks.sh --browser` passes on Pyodide 314.0.8 with the wheels built for
314.0.7. The 3D state stays bit-identical to native (main, cup and churn scenes). No rebuild is needed. The
build toolchain stays at 314.0.7, shared with cairo-wasm and manifold-wasm; `wasm/versions.env` adds
`PYODIDE_RUNTIMES_CHECKED="314.0.7 314.0.8"`. The public site now runs 314.0.8, as Play does. This deviates from
the criterion's wording ("move versions.env to 314.0.8"): moving the *build* pin alone would split us from the
other wheel repositories for no gain.

## Not in this sprint

- Binary mesh resources (the data plane): wait for core's decision on the draft, as coordination asked.
- The shared simulation clock: circuits drafts it; physics reviews.

## Review

- 3 of 3 stories, 5 points. Records are FP-ADR. Core has a first draft of the scene model to decide on. Physics
  runs on Play's Pyodide (314.0.8) without a rebuild, and the public site runs it too (checked live).
- Waiting on others:
  - core's decision on DD-007, and solids' and circuits' reviews;
  - circuits' draft of the shared clock;
  - phone results (FP-62).

## Retrospective

- **Keep:** measuring before answering. The data-plane question looked like "JSON is slow"; the numbers said
  "JSON is fine for frames, binary matters for meshes", and the draft is built on that.
- **Change:** a number in a message to another team was wrong by 2× (vertices against triangles). It was found
  only while writing the next document. Numbers sent out of the repository get the same check as numbers in
  it: say how each was computed, next to the number.
