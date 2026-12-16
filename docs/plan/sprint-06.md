# Sprint 6: a home of its own

| | |
|---|---|
| Dates | 2026-12-16 |
| Goal | The project lives in its own public repository, tested by CI on every push |
| Capacity | 1 point |
| Status | closed |

## Stories

### FP-58: Move to the new repository; switch CI on (points: 1)

**As** a maintainer, **I want** the project in its own repository with CI, **so that** every change is tested on
every operating system without anyone remembering to.

**Acceptance criteria**
- [x] all history is on `main` of `funground-hq/funground-physics`, with commits and authors unchanged
- [x] the CI workflow is in `.github/workflows/` and runs on push
- [x] docs and package metadata point at the new repository; FP-ADR-0020 is superseded
- [ ] the sprint summaries are copied to Lekhagar: split off as FP-65, because Lekhagar is not attached to this work

**Design:** none needed · **ADRs:** [FP-ADR-0028](../adr/0028-the-project-lives-in-funground-hq-funground-physics.md) · **Status:** done (one criterion split off)

**Done notes:** pushed 32 commits. The repository's own first commit, a README, is joined by a merge that keeps
our README.
- The first CI run failed on Ubuntu only, before our code ran: pycairo (FunGround's drawing) has no Linux wheel
  and needs the Cairo headers. The workflow now installs them, as FunGround's own CI does, and the README says
  so.
- The second run: **6 of 6 jobs green**, 163 passed and 1 skipped (CoACD, not installed there).
- `test_the_same_bits_as_everywhere_else` (FP-ADR-0027) passed on Windows and on macOS arm64. With native Linux
  and Pyodide, the rotation digest is now the same on four platforms.

## Review

- Moved without rewriting history. CI runs on three operating systems and two Python versions, all green.

## Retrospective

- **Keep:** a decision record for a temporary arrangement (FP-ADR-0020), with the steps to undo it written in.
  The move followed those steps.
- **Change:** the hand-run checks only ever ran on Linux with a ready-made environment. CI found a Linux install
  step that a new contributor would have hit. Install instructions are now checked by CI on every push.
