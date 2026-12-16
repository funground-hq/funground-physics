# FP-ADR-0028: The project lives in its own repository, funground-hq/funground-physics, with CI on

| | |
|---|---|
| Status | Accepted |
| Date | 2026-12-16 |
| Sprint | 6 |
| Story / design | FP-58; supersedes [FP-ADR-0020](0020-temporary-home-on-a-branch.md) |

**Context.** FP-ADR-0020 kept the project on a branch of `funground-hq/funground` until its own public repository
could be made. That repository now exists: https://github.com/funground-hq/funground-physics.

**Decision.**
- **Home:** `funground-hq/funground-physics`, default branch `main`. All the history was pushed there unchanged:
  the same commits and authors. Its first commit, a README, is joined to that history by a merge that keeps our
  README.
- **CI:** the workflow moved from `ci/github-actions.yml` to `.github/workflows/test.yml`. It runs the tests and
  the link check on Linux, Windows and macOS with Python 3.12 and 3.13, on every push and pull request.
- **The browser checks** (`ci/run_checks.sh --browser`) still run by hand at each sprint's close. They need a
  Pyodide distribution and the WebAssembly wheels, which are not published yet.
- **The old branch** `funground-physics` of `funground-hq/funground` is no longer pushed to. Deleting it is the
  maintainers' choice.

**Consequences.**
- Every push is tested on three operating systems. This is also the first check, on Windows and macOS, that
  `test_the_same_bits_as_everywhere_else` holds (FP-ADR-0027, backlog FP-53).
- Links in docs and the package metadata point at the new repository.

**Alternatives.**
- **Start the new repository with fresh history:** it would lose the authorship and the trail from each
  decision to its commit.
- **Run the browser checks in CI now:** first the wheels need a published home, such as release assets.
