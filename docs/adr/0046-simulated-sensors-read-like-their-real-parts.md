# FP-ADR-0046: Simulated sensors read like their real parts: range always, noise and response when asked

| | |
|---|---|
| Status | Proposed; on branch `fp-117-sensors` |
| Date | 2026-12-17 |
| Sprint | 25 |
| Story / design | PHY-16 (FP-117); circuits' CIR-16 (funground-circuits #67-#70) and CIR-29 (#60) |

**Context.**
- PHY-16: "Simulated sensors: distance, touch, tilt, wheel turns". Done when there are distance, touch, tilt and
  wheel-turn sensors, each with a labelled range and noise, and a car that stops before a wall.
- Circuits already models the same parts (an HC-SR04, an MPU-6050, a 20-slot wheel) and set a pattern in CIR-16.
  Every figure is labelled `datasheet` or `typical` and traced. Noise is seeded, effects are off by default, and
  a reading past the range saturates as the real part's does.
- Coordination (17 Dec): follow that pattern, with the same figures, so the same sensor reads alike in both libraries.

**Decision.**
- **`funground_physics.sensing`**: `DistanceSensor` (HC-SR04), `TiltSensor` (MPU-6050), `TouchSensor` (a small lever
  microswitch) and `WheelSensor` (a slotted wheel in a slot sensor). Each sits on a 2D body.
- **The range is always on**: a real part never reads past it.
  - The HC-SR04 gives None (no echo) nearer than 2 cm or further than 400 cm, as circuits' `measured_cm` does.
  - The MPU-6050's readings stop at the ends of its 16-bit counts: +250.13 and −250.14 °/s at ±250 °/s, set by
    `gyro_range` and `accel_range` as its registers 27 and 28 set them.
  - The switch presses from 0.5 N (typical, assumed). The wheel counts up whichever way it turns: it has one beam.
- **Noise (`noise=True`) and response (`respond=True`) are off by default**, so a lesson that sets a scene reads it
  exactly.
  - Noise is drawn once per world step from `seed`, as the sum of 12 uniform draws less 6. That is exact arithmetic,
    so a seed gives the same noise on every machine.
  - The figures are circuits': HC-SR04 0.3 cm rms; MPU-6050 400 µg/√Hz and 0.005 °/s/√Hz over its power-up
    bandwidth (6.4 mg, 0.08 °/s).
- **A switch's bounce is said, not modelled.** It is a few milliseconds, shorter than a step at 60 steps a second.
- **Sensors that must see every step** (the accelerometer's change of speed, the wheel's slot edges) are told after
  each world step: the world keeps a list of its sensors. Each sensor adds its lines to `world.assumptions()`.
- The touch switch reads the force from Box2D's contact impulses in the last step (impulse ÷ step = force).

**Consequences.**
- A car can be programmed from what it would really know. Example 28 brakes on the distance reading and stops
  22 to 24 cm from the wall, noise or not.
- Wheel counts overstate distance a little when wheels slip (about 4% in example 28), as on a real car.
- The accelerometer's tilt is wrong while the body is pushed about, as a real one's is. Filtering it is left to the
  program.
- 2D only. The 3D world has no sensors yet.

**Alternatives.**
- **Readings past the range clamped to the range's edge for every sensor**: the HC-SR04 does not do that. It gives
  no echo.
- **Noise on by default**: a first lesson's "set 30 cm, read 30 cm" would fail. Circuits chose the same.
- **Box2D sensor shapes for distance**: they say *whether* something is inside, not how far.
