# Sprint 23: lane B: the board link on fg_link 2, against a fake board

| | |
|---|---|
| Dates | 2026-12-17 |
| Goal | A slice of SIM-32: the stand-in controller's `Link` on core's `uno` module, so FP-114's seam has a real plug |
| Capacity | 1 point (coordination, 17 Dec, after #39: "Write a Link adapter in your examples that wraps #64's uno.py: latest_lean() and send_servo(). Mark it 'needs funground #64', and skip its test cleanly when uno.py isn't importable. No real board. One PR, then rest.") |
| Status | done, on a branch; stopped for review |

## Stories

### FP-115 (SIM-32, a slice): A board link on `uno.py` (points: 1)

**Acceptance criteria**
- [x] `examples/controllers/uno_link.py`: `UnoLink(board)` gives `latest_lean()` and `send_servo(degrees)` on an
  `uno.Uno` (funground #64, DEV-26, fg_link 2); marked "needs funground #64" in its docstring and its import error
- [x] neither method waits: `latest_lean()` reads what has arrived and asks for the next reading only when none is on
  its way; `send_servo()` queues `SERVO pin angle` only when the whole-degree angle changes
- [x] the lean sensor stated: an MPU-6050 at I2C address 104, woken by writing 0 to register 107, 14 bytes from
  register 59; lean = atan2 of the accelerometer (no gyroscope filter), lean speed = the gyroscope about the ankle;
  `Mount` says which board axis is which; the servo's middle (`centre`, 90) and direction (`servo_sign`)
- [x] `tests/test_uno_link_adapter.py`: 4 tests against a fake cable that answers as fg_link 2 does; the file skips
  with the reason "needs funground #64" when `uno` cannot be imported (`FUNGROUND_BOARD_DIR` points at core's
  `examples/lessons/board`)

**Follow-up (coordination, 17 Dec, after circuits' CIR-30, funground-circuits #63):**
- [x] the gyroscope at ±500 °/s: register 27 (GYRO_CONFIG) written 8 at wake, 65.5 counts per °/s (a snap reaches
  about 360 °/s; the power-up ±250 °/s clips)
- [x] a complementary filter for the lean (`LeanFilter`, time constant 0.5 s): the gyroscope's turn added up, the
  accelerometer trusted slowly (a swinging body shakes it, up to 3.5 g)
- [x] read faster than it decides: `latest_lean()` can be polled at 300 Hz while `tick()` decides at 30 Hz; the
  filter runs on every reading
- [x] the sensor at the body block's centre, 95.3 mm above the ankle (coordination's decision)
- [x] tests: 6 (2 more: the filter, and polling at 300 Hz with 30 decisions a second)

**Status:** done; stopped for review

**Done notes:**
- Tried with #64's `uno.py` at 796f6ab (dev26-fg-link-protocol): 4 passed. Without it: skipped, with the reason.
  CI has no copy of `uno.py`, so CI skips it until #64 merges and core is installed there.
- Found while testing: a reading asked for and only queued would go out at the *next* `listen()`, so its answer
  came a tick late. `latest_lean()` now calls `listen()` after asking, which writes the request at once. Still
  no waiting.
- Not tried: a real board, the MPU-6050's register numbers (from its register map, not a board), the servo's
  direction and middle on the build, how fast readings really come over the serial line, the filter's time
  constant on a real stand-in (0.5 s is a choice, not tuned). dt is the time between readings' arrivals, to the
  millisecond, so serial jitter goes into it.
