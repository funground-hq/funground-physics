# Backlog

Stories not yet planned into a sprint, roughly in order of value. Each one moves into a sprint page when planned (FP-61 and FP-63 were done in [Sprint 5](sprint-05.md); FP-53 and FP-62 moved to [Sprint 8](sprint-08.md)).

| Story | What | Epic | Points |
|---|---|---|---|
| FP-50 | Run 3D sketches inside funground-web's real runner (with real FunGround and the Cairo wheels) | E4 | 5 |
| FP-51 | A desktop GPU renderer (pygfx or moderngl) for the 3D wire format | E5 | 5 |
| FP-52 | Agree the 3D IR with the Manifold integration session; one shared format | E2, E5 | 3 |
| FP-54 | A neural-network learner example with Stable-Baselines3 on Reach3D | E3, E6 | 3 |
| FP-55 | FunGround: `delta_time` should follow the recording clock when headless (a FunGround change) | E7 | 2 |
| FP-56 | Evaluate Rapier as a second 3D engine (exact concave collisions, smaller download) | E2 | 5 |
| FP-57 | 2D soft bodies (rings of small bodies joined by springs) as a helper | E1 | 3 |
| FP-59 | Box2D: leave the release-candidate pin once box2d-python 3.2.0 is final | E1 | 1 |
| FP-60 | Report the 32-bit shift bug in `mju_writeNumBytes` to MuJoCo upstream | E4 | 1 |
| FP-64 | Find where MuJoCo on Windows departs from the other platforms (FP-53 found two scenes differ; Linux, macOS and Pyodide agree), and ask upstream whether its maths can be made the same everywhere (FP-ADR-0027) | E7 | 2 |
| FP-65 | Copy the sprint summaries and ADR index to Lekhagar, the organisation's records (the rest of FP-58) | E7 | 1 |
| FP-84 | 3D says what 2D now says (FP-83): how MuJoCo shares friction and bounce between two touching bodies (measured first), and that there is no air. Asked for by coordination's review of PR #6 | E2 | 1 |
| FP-85 | A world on core's Clock (funground PR #40, ADR-P2) is a domain: `advance_to` and publish, with the step size fixed for the run. Then `world.step_size = …` and `world.time = …` refuse, with a sentence saying why; a world on its own keeps them (FP-77). Asked for by coordination's review of FP-77; waits for core's Clock to be merged | E2 | 2 |
