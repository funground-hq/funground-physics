# Plan

The work is organised as **epics** (big goals) → **sprints** (one working session each, with one goal) →
**stories** (`FP-NN`, small and checkable). How this works: [docs/process](../process/README.md).

## Epics

| Epic | Goal | Status |
|---|---|---|
| **E1** 2D engine | Box2D physics in FunGround's terms: shapes, joints, games | done (Sprint 1) |
| **E2** 3D engine | MuJoCo physics with Manifold solids, drawn through a renderer-independent IR | done; dented solids (Sprint 4) |
| **E3** Learning | Gymnasium-shaped environments and small learners | done (Sprint 1) |
| **E4** Browser | both engines and the 3D view working in Pyodide and the browser, on phones too | 2D and 3D run in the browser (Sprint 3); phone budget estimated (Sprint 4); faster in Sprint 5 |
| **E5** Renderers | more renderers for the 3D IR: three.js, then a GPU desktop renderer | three.js done (Sprint 3) |
| **E6** Learning material | examples and the learner's guide | done (Sprint 1); grows with each feature |
| **E7** Engineering | process, CI, reproducible builds, quality | process (Sprint 2); own repository and CI (Sprint 6) |

## Sprints

| Sprint | Goal | Points | Status |
|---|---|---|---|
| [1](sprint-01.md) | Build 2D, 3D and learning; examples and docs | (not estimated) | closed |
| [2](sprint-02.md) | Process in place; harden what exists | 11 | closed |
| [3](sprint-03.md) | See the 3D world in the browser | 18 | closed |
| [4](sprint-04.md) | Richer 3D: dented solids, and a phone budget | 9 | closed |
| [5](sprint-05.md) | Lighter and faster in the browser | 7 (5 done) | closed |
| [6](sprint-06.md) | A home of its own: the new repository, CI on | 1 | closed |
| [7](sprint-07.md) | Hands on the 3D world in the browser: pick, drag, look, zoom | 6 | closed |
| [8](sprint-08.md) | The demo on real phones | 8 | open: FP-62 has Android, waits for an iPhone |
| [9](sprint-09.md) | One family of records, and a first draft of the core scene model | 5 | closed |
| [10](sprint-10.md) | A solid falls, and big meshes cross as binary | 5 | closed |
| [11](sprint-11.md) | The honest model: labels, assumptions and problems | 8 | in review (branch `sprint-11`) |
| [12](sprint-12.md) | The learner ladder: physics' rungs | 5 | in progress (branches) |
| [13](sprint-13.md) | 3D says what 2D says; the world on core's clock | 3 | done, in review (branches) |
| [14](sprint-14.md) | Lane B: learning, said honestly and on the core clock | 6 | done (branches) |
| [15](sprint-15.md) | Lane B: balance three ways, real motors, solids to collide with | 6 | done (branches) |
| [16](sprint-16.md) | Lane B, B2: a figure in physics, driven, learning to stand | 6 | done (branches); FP-95 open |
| [17](sprint-17.md) | Lane B: learn to stand, the rest | 3 | four steps (branches); met by the figure, not by learning |
| [18](sprint-18.md) | Lane B: a fair cross-entropy method, then PPO | 13 | done (branches); SIM-27 done; a scripted step falls short, on every body tried |
| [19](sprint-19.md) | Lane B: the same task four ways; learning in stages; same seed, same result; steps a second; search beside reward learning | 9 | done (branches) |
| [20](sprint-20.md) | Lane B: your own environment; where training runs; the learning ladder; a 3-week outline | 6 | done (branches) |
| [21](sprint-21.md) | Lane B: the one-servo stand-in, its gaps to real hardware, and why randomisation matters | 3 | done (branches) |
| [22](sprint-22.md) | Lane B: the trained controller as a plain file, run with no physics, and the seam for the board link | 2 | done (branches) |
| [23](sprint-23.md) | Lane B: the board link on fg_link 2 (`uno.py`), against a fake board | 1 | done (branches) |

The [backlog](backlog.md) holds stories not yet planned into a sprint.

```
 Sprint 1 ███████████████ 2D · 3D · learning · examples · docs · MuJoCo spike      closed
 Sprint 2 ████            process · CI · smooth drawing · inertia · pinned builds          closed
 Sprint 3 ██████          3D wire format · three.js viewer · 3D in Pyodide · browser demo  closed
 Sprint 4 ███             dented solids · phone budget · browser docs                     closed
 Sprint 5 ██▌             faster wire messages · no rebuilds on add/remove · exact maths   closed
```

**In short:** seven epics. Sprint 1 built most of the engine. Sprints 2–4 add process and hardening, then 3D
in the browser, then richer 3D.
