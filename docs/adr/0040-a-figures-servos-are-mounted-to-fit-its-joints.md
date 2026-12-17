# FP-ADR-0040: A figure's servos are mounted to fit its joints; poses come from a stand-in timeline

| | |
|---|---|
| Status | Proposed; on branch `fp-93-figure-servos` |
| Date | 2026-12-16 |
| Sprint | 16 |
| Story / design | FP-93 (the portfolio's PHY-24); builds on [FP-ADR-0037](0037-a-real-motor-drives-a-plain-hinge.md) and [FP-ADR-0039](0039-a-figure-is-built-from-a-small-rig-interface.md) |

**Context.**
- PHY-24: "Motors at every joint, driven by targets, with their limits from the rig"; done when "each joint motor
  follows a target angle with a top speed and turning force; a pose from the timeline can drive the body".
- FP-90's servo has its own travel (an MG996R: ±60°). A knee's range from the rig is 0° to 120°: the same width,
  but not centred.
- There is no animation timeline yet.

**Decision.**
- `Figure(world, rig, servos=spec)` puts a servo (FP-90's model) on every joint, or `servos={joint: spec}` on
  some. Each servo's **travel is its joint's limits from the rig**, as if mounted to fit, the way a robot builder
  turns a servo horn. A line says so, whatever the servo's own travel.
- `figure.pose({joint: angle})` sends targets. A target past a limit stops at the limit, and `pose` returns the
  joints it stopped and the angle each was asked for (ANI-21's "posing past a limit stops at the limit and says
  so").
- `Timeline([(time, pose), ...], loop)` blends keys joint by joint in a straight line, as a stand-in for the
  animation tools' timeline. `figure.pose(timeline.at(world.time))` each frame drives the body.

**Consequences.**
- The stand-in with MG996Rs stands for 10 s and squats to 40° over a second. Its torso drops by what the leg
  geometry says, 0.17 m × (1 − cos 40°), to within 2 mm.
- With SG90s it squats to 30° at exactly its stall torque, and collapses at 40°, saying which servos stalled.
- Sent straight to a 40° squat, it tips over with no servo stalled: too fast, not too weak. A timeline that eases
  in is how a pose should be reached; the example and the tests show both.
- A rig whose joint range is wider than any real servo's travel still gets that range. Checking it against a part
  is left to the learner, and the line points at it.

**Alternatives.**
- **Intersect the servo's travel with the joint's range.** A knee would reach only 60°, because a servo's
  numbers say nothing about how it is mounted.
- **Angle servos from MuJoCo's position actuators** (3D's `motor="angle"`): they have no top speed and no torque
  falling with speed, so a figure would never be "too fast" or "too weak" the way a real one is.
