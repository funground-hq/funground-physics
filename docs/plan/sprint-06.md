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
- [x] docs and package metadata point at the new repository; ADR-0020 is superseded
- [ ] the sprint summaries are copied to Lekhagar: split off as FP-65, because Lekhagar is not attached to this work

**Design:** none needed · **ADRs:** [ADR-0028](../adr/0028-the-project-lives-in-funground-hq-funground-physics.md) · **Status:** done (one criterion split off)

**Done notes:** pushed 32 commits. The repository's own first commit, a README, is joined by a merge that keeps
our README. The first CI run is the first test on Windows and macOS (FP-53).

## Review

- Moved without rewriting history. CI runs on three operating systems and two Python versions.

## Retrospective

- **Keep:** a decision record for a temporary arrangement (ADR-0020), with the steps to undo it written in.
  The move followed those steps.
