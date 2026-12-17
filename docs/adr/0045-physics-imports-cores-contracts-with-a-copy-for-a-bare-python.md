# FP-ADR-0045: physics imports core's contracts, with a copy of core's honest module for a bare Python

| | |
|---|---|
| Status | Proposed; on branch `fp-116-core-contracts` |
| Date | 2026-12-17 |
| Sprint | 24 |
| Story / design | FP-116; core's ADR-013 (the clock) and ADR-014 (the honest model, PLT-9: funground #54); funground #48 (packaging) |

**Context.**
- `funground_physics/honest.py` was a stand-in for core's honest model, with the same names and fields. Core's is now
  on funground main: `funground.core_contracts` (`Assumption`, `Explanation`, `Value`, the three lists, and
  `untraced()`, the test that every number in a line's text is in its values), with the `Clock`.
- Coordination (17 Dec): import from `funground.core_contracts`, with `traceable = untraced`; keep `worst()` and
  `sig()`, which core does not have; run the clock tests against core's `Clock`, not skip them.
- FP-ADR-0024: physics, 3D and learning run in a bare Python, without FunGround (a browser worker, a training server).
  Importing `funground.core_contracts` imports all of FunGround first, Cairo included (about 0.1 s). Every world
  imports `honest`, so a plain import from core would break FP-ADR-0024.

**Decision.**
- **With FunGround installed, physics uses core's own classes and test.** `honest.Assumption` *is*
  `funground.core_contracts.Assumption`, so circuits, solids and physics pass the same objects around.
  `traceable` is `untraced`.
- **Without FunGround, a copy of core's module.** `funground_physics/_core_honest.py` is core's
  `core_contracts/honest.py`, byte for byte below a two-line header, written by `tools/sync_core_contracts.py`. The
  colour table already works this way (FP-ADR-0024). `tests/test_core_contracts.py` checks the copy is still core's
  file, and that a world's lines are the same with FunGround hidden.
- `worst()`, `sig()`, `mass_text()`, `volume_text()` and `step_line()` stay physics' own.
- The clock tests run against `funground.core_contracts.Clock` and a stand-in. The stand-in shows what a domain needs of a
  clock, with no FunGround. Core's `Clock.reset()` exists now, so that test no longer skips.
- CI already installs FunGround from main (`funground @ git+…@main`); that is where `core_contracts` is.

**Consequences.**
- Core's test replaces physics' own `traceable()`. Core's accepts numbers that a line's `subject` or a value's `source`
  cite. Physics' also accepted a number shown to 3 significant figures (`sig()`) that rounding to the shown decimals
  does not give. Every line physics writes passes core's test: the full suite passed unchanged.
- With FunGround installed, `import funground_physics` now loads FunGround (about 0.1 s), where before it loaded
  only on drawing. In a bare Python nothing changes.
- When core changes its honest module, `tests/test_core_contracts.py` fails until `python tools/sync_core_contracts.py`
  is run: the copy cannot drift silently.

**Alternatives.**
- **Import core's module always:** breaks FP-ADR-0024 in a bare Python.
- **Keep physics' stand-in, matched field by field:** two classes that look the same but are not, so an `isinstance`
  across builds fails. And its test differs from core's.
- **Load core's `honest.py` by file path without importing `funground`:** depends on where core keeps the file, and
  hides the import from packaging.
