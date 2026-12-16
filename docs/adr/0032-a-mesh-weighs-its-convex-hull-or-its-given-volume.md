# FP-ADR-0032: A mesh weighs its convex hull, or the volume it is given

| | |
|---|---|
| Status | Accepted |
| Date | 2026-12-16 |
| Sprint | 10 |
| Story / design | FP-75; solids' interface FS-S-001 (`mesh_resource`) |

**Context.**
- MuJoCo works out a mesh's mass and inertia from its shape. Its default method, `LEGACY`, is wrong for a
  shape with dents or a hollow. A test cup weighed 1.064 kg; its convex hull holds 0.8 kg and the cup itself
  0.35 kg.
- That body collides as its hull (FP-ADR-0025), so it weighed neither what it collides as nor what it is.
- Solids hands physics a solid's exact volume (`solid.volume`), and a printed part should weigh what it will
  weigh in the hand.

**Decision.**
- **Every mesh is compiled with `inertia = CONVEX`.** A mesh body weighs what its convex hull holds, the shape
  it collides as. That is exact for hulls and for given convex pieces.
- **`world.mesh(..., volume=V)` overrides it.** The body weighs `density × 1000 × V` kg, whatever it collides
  as. The mass is shared among its collision shapes in proportion to their own volumes, as MuJoCo geom masses
  (box sizes, or `Mesh.volume` by the divergence theorem). So the centre of mass follows the collision shapes.
- `body.approximations` says which applies, in a sentence (the honest model).

**Consequences.**
- Dented mesh bodies colliding as their hull now weigh their hull, with a heavier, more correct mass and
  inertia. Balls, boxes and capsules are unchanged, as are the recorded 3D digests (their scenes have no free
  mesh).
- With `volume=`, a printed part's mass is exact. Its inertia is that of its collision shapes scaled to that
  mass, close but not exact for a dented part.

**Alternatives.**
- **`EXACT` inertia:** the mesh's own volume, so a hull-colliding cup would weigh the cup. But it would collide
  as a full block while weighing as a cup, which is confusing. `volume=` gives the exact mass openly instead.
- **`SHELL`:** for thin surfaces, not solids.
