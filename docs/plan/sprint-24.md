# Sprint 24: core's contracts

| | |
|---|---|
| Dates | 2026-12-17 |
| Goal | Use core's honest model and Clock (`funground.core_contracts`, on funground main since #48 and #54) |
| Capacity | 2 points (coordination, 17 Dec: "do the core switch: one PR off physics main. Import from funground.core_contracts, with traceable = untraced. Keep worst() and sig() locally. Make your Clock tests run for real, not skip. Pin or install funground from main in CI.") |
| Status | done, on a branch; stopped for review |

Sprints 19-23 are on open branches (#23-#40), not yet on main; this one is off main.

## Stories

### FP-116: physics imports core's contracts (points: 2)

**Acceptance criteria**
- [x] `funground_physics.honest` imports `Assumption`, `Explanation`, `Value`, `LABELS`, `KINDS`, `ABOUTS`,
  `numbers_in` and `untraced` from `funground.core_contracts`; `traceable = untraced`; `worst()` and `sig()` stay
  physics' own
- [x] FP-ADR-0024 kept: without FunGround, a byte-for-byte copy of core's module (`_core_honest.py`,
  `tools/sync_core_contracts.py`), checked against the installed core (FP-ADR-0045)
- [x] the clock tests run against `funground.core_contracts.Clock`: 21 of them, `reset()` included, none skipped
- [x] CI installs FunGround from main (it already did: `funground @ git+...@main`)
- [x] tests: 4 in `tests/test_core_contracts.py`

**Status:** done; stopped for review

**Done notes:**
- Core's `untraced()` passed every line physics writes: the full suite passed with no other change (383 passed,
  1 skipped: funground_solid not installed here).
- The old clock test looked for `funground._simulation` (PR #40, closed). Core's Clock is
  `funground.core_contracts.Clock`.
- Importing `funground.core_contracts` loads all of FunGround, Cairo included (about 0.1 s). FP-ADR-0045 records why
  the copy exists.
- The open branches (#23-#40) still use `traceable`, which still works. With this `honest.py` dropped into the top of
  the stack (fp-115), its suite passes: 414 passed, 25 skipped. Core's test passes their lines too.
- **For when the stack catches up with main:** three places on those branches look for core's Clock at
  `funground._simulation` (closed PR #40), so their clock tests skip rather than run: `tests/test_clock_domain.py`
  (this PR fixes it on main), `tools/same_seed.py` with `tests/test_same_seed.py`, and
  `tests/test_your_environment.py`. Each needs `funground.core_contracts.Clock`.
- Found on the way: a leftover `funground/_simulation/` folder (only `__pycache__`, git-ignored) in the local FunGround
  checkout made `funground._simulation` importable as an empty package, so those tests failed instead of skipping.
  It was deleted. CI installs FunGround fresh, so it never had that folder.
