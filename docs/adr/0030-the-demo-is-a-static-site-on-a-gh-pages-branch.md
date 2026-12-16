# FP-ADR-0030: The demo is a static site on a gh-pages branch

| | |
|---|---|
| Status | Accepted |
| Date | 2026-12-16 |
| Sprint | 8 |
| Story / design | FP-70, [DD-006](../design/DD-006-the-demo-on-a-public-page.md) |

**Context.**
- Phones need the demo at a public address (FP-62).
- The MuJoCo Pyodide wheel is built by hand (wasm.md); CI does not build it.
- This session can push branches, but it cannot change repository settings or upload release files.

**Decision.**
- `tools/build_site.py` builds a static site with everything the demo needs, including the six Pyodide files
  it uses and the MuJoCo wheel.
- The built site is checked in headless Chromium behind a plain static server, then pushed as the single commit
  of an orphan `gh-pages` branch. It is replaced, not appended, on each rebuild.
- GitHub Pages serves that branch. (GitHub switched it on by itself when the branch first appeared.)

**Consequences.**
- The published files are exactly the checked files.
- The site is rebuilt by hand, when the demo changes or a wheel is rebuilt; it can lag behind `main`.
- `main`'s history stays free of binaries; only `gh-pages` holds them, in one commit.

**Alternatives.**
- **An Actions workflow that deploys on every push:** needs the wheel stored somewhere CI can fetch it. Revisit
  when the wheel is built in CI or published as a release.
- **Pyodide from the jsDelivr CDN:** smaller, but not checkable from here, and a third party at run time.
