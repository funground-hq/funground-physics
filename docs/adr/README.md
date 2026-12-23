# Architecture Decision Records

One decision per file. Each has a **status**:
- *Proposed*: under discussion.
- *Accepted*: in force.
- *Superseded by FP-ADR-NNNN*: replaced, but kept so the history of a choice can be read.

**Names.** Physics' records are **FP-ADR-NNNN**: FP for funground-physics, as its stories are FP-NN. FunGround
core has its own ADR-001…010, and the two must not be confused. The files keep their names (`0022-….md`), so
links from elsewhere still work. They were plain ADR-NNNN until Sprint 9 (FP-72).

Records are never deleted. New ones use the [template](../process/templates/adr.md) and take the next number.
All decisions are open for discussion: change one by writing a new ADR that supersedes it.

FP-ADR-0001…0018 were made in Sprint 1 and recorded after the fact. They were D1–D18 in the old single file.

| ADR | Decision | Status | Sprint |
|---|---|---|---|
| [FP-ADR-0001](0001-2d-units-pixels-y-down-degrees-clockwise.md) | 2D units: pixels, y down, degrees clockwise | Accepted | 1 |
| [FP-ADR-0002](0002-3d-units-metres-z-up-degrees.md) | 3D units: metres, z up, degrees | Accepted | 1 |
| [FP-ADR-0003](0003-fixed-step-accumulator-at-most-8-steps-a-frame.md) | Fixed step, accumulator, at most 8 steps a frame | Accepted | 1 |
| [FP-ADR-0004](0004-the-provider-boundary.md) | The provider boundary | Accepted | 1 |
| [FP-ADR-0005](0005-box2d-v3-via-box2d-python-3-2-0rc1.md) | Box2D v3 via box2d-python 3.2.0rc1 | Accepted | 1 |
| [FP-ADR-0006](0006-ground-chooses-the-chain-direction.md) | `ground()` chooses the chain direction | Accepted | 1 |
| [FP-ADR-0007](0007-3d-an-engine-neutral-description-rebuilt-lazily.md) | 3D: an engine-neutral description, rebuilt lazily | Accepted; sped up by FP-ADR-0026 | 1 |
| [FP-ADR-0008](0008-the-3d-scene-ir.md) | The 3D scene IR | Accepted | 1 |
| [FP-ADR-0009](0009-bounce-on-mujoco-s-soft-contacts.md) | Bounce on MuJoCo's soft contacts | Accepted | 1 |
| [FP-ADR-0010](0010-motor-strength-the-force-torque-limit.md) | Motor strength = the force/torque limit | Accepted | 1 |
| [FP-ADR-0011](0011-meshes-collide-as-their-convex-hull.md) | Meshes collide as their convex hull | Accepted; extended by FP-ADR-0025 | 1 |
| [FP-ADR-0012](0012-scripted-3d-bodies-are-mocap-bodies.md) | Scripted 3D bodies are mocap bodies | Accepted | 1 |
| [FP-ADR-0013](0013-push-thrust-twist.md) | push, thrust, twist | Accepted | 1 |
| [FP-ADR-0014](0014-no-numpy-in-the-2d-and-learning-core.md) | No numpy in the 2D and learning core | Accepted | 1 |
| [FP-ADR-0015](0015-tiny-pure-python-learners.md) | Tiny pure-Python learners | Accepted | 1 |
| [FP-ADR-0016](0016-gymnasium-shaped-not-gymnasium-dependent.md) | Gymnasium-shaped, not Gymnasium-dependent | Accepted | 1 |
| [FP-ADR-0017](0017-determinism.md) | Determinism | Accepted; extended by FP-ADR-0027 | 1 |
| [FP-ADR-0018](0018-a-separate-distribution.md) | A separate distribution | Accepted | 1 |
| [FP-ADR-0019](0019-process-in-the-repository.md) | Plans, designs and decisions live in the repository | Accepted | 2 |
| [FP-ADR-0020](0020-temporary-home-on-a-branch.md) | A temporary home on a branch of funground-hq/funground | Superseded by FP-ADR-0028 | 2 |
| [FP-ADR-0021](0021-draw-a-blend-of-the-last-two-steps.md) | Draw a blend of the last two physics steps | Accepted | 2 |
| [FP-ADR-0022](0022-a-wire-format-for-the-3d-ir.md) | A versioned wire format for the 3D IR: JSON with base64 float32 arrays | Accepted | 3 |
| [FP-ADR-0023](0023-physics-in-a-worker-three-js-on-the-page.md) | In the browser, physics runs in a Web Worker and three.js draws on the page | Accepted | 3 |
| [FP-ADR-0024](0024-the-3d-core-runs-without-funground.md) | The physics and learning core runs without FunGround installed | Accepted | 3 |
| [FP-ADR-0025](0025-dented-solids-collide-as-boxes-from-voxels.md) | Dented solids collide as boxes made from voxels; better tools are opt-in | Accepted | 4 |
| [FP-ADR-0026](0026-add-and-remove-bodies-by-recompiling-the-kept-spec.md) | Add and remove free bodies by recompiling the kept MjSpec | Accepted | 5 |
| [FP-ADR-0027](0027-numbers-for-the-engines-come-from-exact-arithmetic.md) | Numbers we give the engines come from exact arithmetic, not the platform's maths library | Accepted | 5 |
| [FP-ADR-0028](0028-the-project-lives-in-funground-hq-funground-physics.md) | The project lives in its own repository, funground-hq/funground-physics, with CI on | Accepted | 6 |
| [FP-ADR-0029](0029-input-crosses-to-the-worker-as-a-snapshot-with-each-tick.md) | Input crosses to the worker as a snapshot with each tick | Accepted | 7 |
| [FP-ADR-0030](0030-the-demo-is-a-static-site-on-a-gh-pages-branch.md) | The demo is a static site on a gh-pages branch | Accepted | 8 |
| [FP-ADR-0031](0031-live-mesh-messages-carry-their-arrays-as-transferred-buffers.md) | Live mesh messages carry their arrays as transferred buffers | Accepted | 10 |
| [FP-ADR-0032](0032-a-mesh-weighs-its-convex-hull-or-its-given-volume.md) | A mesh weighs its convex hull, or the volume it is given | Accepted | 10 |
| [FP-ADR-0033](0033-time-is-steps-times-the-step-size.md) | Time is steps × step size; a pause empties the accumulator; dropped time is counted | Accepted (branch) | 12 |
| [FP-ADR-0034](0034-physics-follows-the-honest-model-with-a-stand-in-for-cores-types.md) | Physics follows core's honest model, with a stand-in for core's types | Accepted (in review) | 11 |
| [FP-ADR-0035](0035-a-world-on-cores-clock-is-a-domain.md) | A world on core's clock is a domain; while joined, the clock owns step size and time | Proposed | 13 |
| [FP-ADR-0036](0036-an-environment-on-cores-clock.md) | An environment on core's clock is a domain; observations are the agent step's own | Proposed | 14 |
| [FP-ADR-0037](0037-a-real-motor-drives-a-plain-hinge.md) | A real motor drives a plain hinge, every step, within its datasheet's limits | Proposed | 15 |
| [FP-ADR-0038](0038-concave-shapes-convex-pieces-today-rapier-to-be-evaluated.md) | Concave shapes: convex pieces today, made once and used everywhere; Rapier next, not MuJoCo's SDF | Proposed | 15 |
| [FP-ADR-0039](0039-a-figure-is-built-from-a-small-rig-interface.md) | A figure is built from a small rig interface; a stand-in rig until the animation tools make one | Proposed | 16 |
| [FP-ADR-0040](0040-a-figures-servos-are-mounted-to-fit-its-joints.md) | A figure's servos are mounted to fit its joints; poses come from a stand-in timeline | Proposed | 16 |
| [FP-ADR-0041](0041-numbers-read-back-and-random-draws-come-from-exact-arithmetic.md) | Numbers read back from the engines, and a learner's random draws, come from exact arithmetic too; MuJoCo's runs are bound to the machine | Proposed | 19 |
| [FP-ADR-0042](0042-your-own-environment-is-a-scene-and-four-named-parts.md) | Your own environment is a scene function and four named parts, with a reward that says itself | Proposed | 20 |
| [FP-ADR-0043](0043-the-gaps-to-real-hardware-are-knobs-drawn-by-seed.md) | The gaps to real hardware are knobs, drawn per episode by its seed, and labelled as guesses | Proposed | 21 |
| [FP-ADR-0044](0044-a-trained-controller-leaves-as-a-plain-file-with-a-runner-that-never-waits.md) | A trained controller leaves the simulation as a plain file, run by a runner whose link never waits | Proposed | 22 |
| [FP-ADR-0049](0049-ppo-is-left-out-for-now-with-an-optional-path.md) | PPO is left out for now; an optional path for advanced users, desktop only | Accepted | 18 |

**In short:** one decision per file, numbered, with a status. Change a decision by superseding it, never by
deleting it.
