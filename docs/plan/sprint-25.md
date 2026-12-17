# Sprint 25: lane B: simulated sensors

| | |
|---|---|
| Dates | 2026-12-17 |
| Goal | PHY-16: "Simulated sensors: distance, touch, tilt, wheel turns" |
| Capacity | 3 points (coordination, 17 Dec: "Done line: distance, touch, tilt and wheel-turn sensors, each with a labelled range and noise, plus a car that stops before a wall. ... Follow circuits' CIR-16 pattern ... Where a real part exists, use its figures (HC-SR04 for distance at 2–400 cm and 0.3 cm rms; MPU-6050 for tilt), so the same sensor reads alike in both libraries. One PR, then report.") |
| Status | done, on a branch; stopped for review |

Off #41 (FP-116, core's contracts), not the #23 stack. No open PR or branch had sensors (checked first).

## Stories

### FP-117 (PHY-16): Simulated sensors (points: 3)

**Acceptance criteria**
- [x] `DistanceSensor`: an HC-SR04; 2 to 400 cm (datasheet), else None; noise 0.3 cm rms (typical, as circuits);
  `respond`: one measurement every 60 ms (datasheet)
- [x] `TiltSensor`: an MPU-6050; tilt from the accelerometer, turning from the gyroscope; saturates at its 16-bit
  counts (±250 °/s, ±2 g at power-up; registers 27 and 28's ranges); noise 6.4 mg and 0.08 °/s rms (datasheet,
  as circuits #60)
- [x] `TouchSensor`: a microswitch pressed from 0.5 N (typical, assumed); its force from Box2D's contact impulses;
  its bounce said, not modelled (shorter than a step)
- [x] `WheelSensor`: a 20-slot wheel (typical, as circuits), 40 counts a turn, up whichever way; edge jitter 0.5°
  rms (typical, assumed) with noise
- [x] every figure labelled datasheet or typical, each line traced by core's `untraced()`; noise seeded and
  the same on every machine; effects off by default (FP-ADR-0046)
- [x] [example 28](../../examples/28_car_stops_before_a_wall.py): a car brakes when its distance sensor reads under
  25 cm, and stops 22 to 24 cm from the wall, noise on or off; its bumper is never pressed
- [x] tests: 18 in `tests/test_sensing.py`; the joints guide has a section on sensors

**Status:** done; stopped for review

**Done notes:**
- Found while building the car: on a switch over the whole chassis, the car's tail pressed the floor as it
  pulled away (0.53 N against 0.5). A real car's bump switch is on its nose, so the example has a bumper on the
  nose with the switch behind it.
- The wheel's count says the car rolled about 275 cm when it moved about 264: its wheels slip, as a real car's do.
- Not done: sensors in the 3D world; a light sensor (circuits has one, physics has no light).
