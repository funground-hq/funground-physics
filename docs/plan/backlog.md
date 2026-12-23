# Backlog

Stories not yet planned into a sprint, roughly in order of value. Each one moves into a sprint page when planned (FP-61 and FP-63 were done in [Sprint 5](sprint-05.md); FP-53 and FP-62 moved to [Sprint 8](sprint-08.md); FP-84 and FP-85 to [Sprint 13](sprint-13.md)).

| Story | What | Epic | Points |
|---|---|---|---|
| FP-50 | Run 3D sketches inside funground-web's real runner (with real FunGround and the Cairo wheels) | E4 | 5 |
| FP-51 | A desktop GPU renderer (pygfx or moderngl) for the 3D wire format | E5 | 5 |
| FP-52 | Agree the 3D IR with the Manifold integration session; one shared format | E2, E5 | 3 |
| FP-54 | A neural-network learner (PPO, Stable-Baselines3): **left out for now**, "No PyTorch dependency for now => no PPO" (decision, 23 Dec; [FP-ADR-0049](../adr/0049-ppo-is-left-out-for-now-with-an-optional-path.md)). Measured once on #23 (unmerged); bringing it back needs a new decision | E3, E6 | 3 |
| FP-55 | FunGround: `delta_time` should follow the recording clock when headless (a FunGround change) | E7 | 2 |
| FP-56 | Evaluate a second 3D engine for games and play, keeping MuJoCo for robots and learning. Candidates: Rapier (exact concave collisions, smaller download) and Box3D (0.1.0, MIT, Box2D v3's design: the same friction, bounce and contact rules as our 2D world, and cross-platform determinism). Measure for each: (1) does it build for Pyodide, and how big is the download; (2) how many bodies the Nokia phone manages, against MuJoCo's 10; (3) whether FP-53's Windows difference goes away; (4) how much binding code our 3D API needs (neither has official Python bindings for this). Box3D notes: moving bodies are convex only (meshes are static), no rewind, single-threaded by default. First numbers, from FP-91's bake-off ([DD-008](../design/DD-008-concave-shapes-bake-off.md)): Rapier's triangles hold a cup and a ring over a peg to within 0.3 mm, made at once, 3.1 MB of WebAssembly (1.2 MB gzipped) | E2 | 5 |
| FP-57 | 2D soft bodies (rings of small bodies joined by springs) as a helper | E1 | 3 |
| FP-59 | Box2D: leave the release-candidate pin once box2d-python 3.2.0 is final | E1 | 1 |
| FP-60 | Report the 32-bit shift bug in `mju_writeNumBytes` to MuJoCo upstream | E4 | 1 |
| FP-64 | Find where MuJoCo on Windows departs from the other platforms (FP-53 found two scenes differ; Linux, macOS and Pyodide agree), and ask upstream whether its maths can be made the same everywhere (FP-ADR-0027). FP-105 found MuJoCo differs between Linux and Pyodide too, from physics step 24 of Reach3D ([DD-014](../design/DD-014-same-seed-same-result.md)) | E7 | 2 |
| FP-65 | Copy the sprint summaries and ADR index to Lekhagar, the organisation's records (the rest of FP-58) | E7 | 1 |
| FP-108 | Bug, not investigated: in Pyodide under Node, a string returned from `runPythonAsync` after the 5-run MuJoCo measure of `tools/steps_per_second.mjs` came back as zero bytes (the 1-run measure returned it fine). The tool prints from Python instead (FP-106). Find whether it is Pyodide, MuJoCo's wheel or memory growth, and report it upstream if it is theirs | E4 | 1 |
