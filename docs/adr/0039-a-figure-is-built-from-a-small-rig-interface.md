# FP-ADR-0039: A figure is built from a small rig interface; a stand-in rig until the animation tools make one

| | |
|---|---|
| Status | Proposed; on branch `fp-92-stand-in-figure` |
| Date | 2026-12-16 |
| Sprint | 16 |
| Story / design | FP-92 (the portfolio's PHY-23); waits for ANI-21 (joints with limits and a rest pose) for real rigs |

**Context.**
- PHY-23: "The rig becomes a physical body: each bone a body, each joint a hinge with its limits, mass from the
  solid". It needs ANI-21's rig format, which is not built.
- Coordination (16 Dec): side-step it with a stand-in figure built in code, behind one small interface (bones,
  parents, joint axes and limits) that ANI-21's rig can plug into later, and say the stand-in is simplified.
- MuJoCo's bodies form a tree: each body has at most one joint to its parent (physics already refuses loops).

**Decision.**
- **The interface is three frozen dataclasses** in `funground_physics.figure`; physics reads nothing else.
  - `Bone(name, parent, shape, start, end, size, mass)`, in the straight pose, metres, z up.
  - `RigJoint(name, bone, point, axis, limits)`: the joint that holds `bone` to its parent; limits in degrees
    from the straight pose.
  - `Rig(name, bones, joints, source, label, notes)`. `Rig.check()` refuses what physics cannot build, saying
    why: two roots, a bone with two joints, a joint with no bone, limits the wrong way round.
- **One joint per bone.** A joint that turns two ways (a hip) is two joints with a small bone between, as servo
  brackets are on a real robot. ANI-21's ball-like joints will be split the same way when they plug in.
- **The rig's mass, not the shape's.** Each bone's mass is the rig's (a part's mass, FP-75). When rigs come from
  solids (PHY-10), the solid's measured mass goes there.
- **The stand-in** (`stand_in()`): a small two-legged robot, 33 cm and 0.97 kg, 11 bones and 10 joints, shaped
  as hobby bipeds are (hip roll and pitch, knee, ankle pitch and roll). Its lines say it is a stand-in built in
  code, labelled `simplified`, with masses given in code, not measured.
- `Figure(world, rig, at)` builds it: `bodies`, `joints`, `mass`, `balance_point`, `angles()`,
  `past_limits()`, `lines()`.

**Consequences.**
- Dropped, the stand-in folds at its knees, hips and ankles and falls. No joint goes more than 1.2° past a limit:
  MuJoCo's limits are soft, and a line says so.
- ANI-21's rig plugs in by producing `Rig`. Nothing in the physics changes.
- Only hinges. A rig that needs a ball joint is split into hinges, or waits for a decision of its own.

**Alternatives.**
- **MuJoCo's own model format (MJCF) as the rig.** It is engine-specific, and the animation tools should not have
  to write it.
- **Several joints on one body.** MuJoCo allows it, but our world's tree (one joint per child) would need
  changing, and servo brackets make the stand-in truer to real robots anyway.
