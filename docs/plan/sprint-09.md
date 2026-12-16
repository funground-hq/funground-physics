# Sprint 9: one family of records, and a first draft of the core scene model

| | |
|---|---|
| Dates | 2026-12-16 |
| Goal | Answer the 16 Dec direction (lekhagar `core-direction-16dec`; coordination review): our records named FP- throughout, the first draft of core's scene model for review, and one Pyodide version with Play |
| Capacity | 5 points |
| Status | in progress (Sprint 8 stays open only for FP-62, the phone results) |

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
- [ ] a design note covers identity, lifecycle, transforms, units (z up, metres), mesh resources, static and
  dynamic updates, cameras, and extension references to physics, geometry and circuits (Runtime §5.2, §9)
- [ ] it starts from wire format v1 (FP-ADR-0022) and answers each point of solids' note
- [ ] it separates the control plane (JSON) from the data plane (typed arrays), with the measured costs
- [ ] it is marked a draft for core: no format or code change until core decides; sent to coordination and solids
  as a link

**Design:** DD-007 (the draft itself) · **ADRs:** none until core decides · **Status:** planned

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
