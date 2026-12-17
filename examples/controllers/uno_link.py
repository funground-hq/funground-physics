"""A board link for the stand-in controller: core's `uno` module (fg_link 2) behind `latest_lean()` and
`send_servo()` (FP-115). **Needs funground #64** (DEV-26: `examples/lessons/board/uno.py`), not merged yet.
**Not tried on a real board.** Simulation-trained controller; real hardware not tested.

    import uno                                            # funground's examples/lessons/board/uno.py
    from uno_link import UnoLink
    from funground_physics.stand_in_controller import Controller, tick

    board = uno.connect("COM4")                           # opening the cable restarts the Uno (about 2 s)
    link = UnoLink(board, servo_pin=9)
    controller = Controller.load("stand_in.json")
    # then, 30 times a second, from your own clock (a FunGround draw() at 30 frames a second, say):
    tick(controller, link)                                # reads the newest lean, sends the servo angle, never waits
    # and, faster (300 times a second, say), from a faster loop: each new reading goes through the lean filter
    link.latest_lean()

    the stand-in controller                UnoLink                               uno.Uno (fg_link 2)
    ──────────────────────                 ────────────────────────────────      ─────────────────────────────
    tick() ─► latest_lean()  ─────────────► listen(); newest MPU-6050 reading ◄── "I2C 104 b0 … b13"
                                            asks for the next one if none is      ─► "I2C R 104 14 59"
                                            on its way
           ─► send_servo(degrees) ────────► 90 + degrees, a whole number 0-180 ─► "SERVO 9 102"

**The lean sensor** is an MPU-6050 board on the Uno's I2C pins (A4, A5), at the body block's centre, 95.3 mm above
the ankle (coordination, 17 Dec, with circuits' CIR-30). One read of 14 bytes from register 59 gives its
accelerometer, its temperature and its gyroscope. The numbers used are from the MPU-6050's register map, **not checked
on a board**: address 104 (0x68); register 107 (power) written 0 to wake it; register 27 (gyroscope range) written 8
for ±500 °/s, 65.5 counts per °/s (a snap reaches about 360 °/s, which the power-up ±250 °/s would clip: CIR-30);
±2 g, 16384 counts a g.

    lean        a complementary filter, updated on every reading that arrives:
                  lean = a × (lean + rate × dt) + (1 − a) × accelerometer lean,   a = TAU / (TAU + dt)
                the gyroscope's turn, added up, follows fast moves; the accelerometer's atan2(forward, up) pulls it
                back slowly, with a time constant TAU = 0.5 s, so the gyroscope's drift cannot build up. Trusted
                slowly because a swinging body shakes the accelerometer (CIR-30: up to 3.5 g at 95 mm). dt is the
                time between the readings' arrivals, as the board module logged them (to the millisecond).
    lean speed  the gyroscope about the ankle's axis, in degrees a second, as read

**Read faster than you decide.** CIR-30 found that reading the gyroscope only once per 30 Hz decision lets the loop
ring by ±7°. Call `latest_lean()` from a fast loop (300 times a second, as circuits does): each call takes what has
arrived, runs the filter on every new reading, and asks for the next. `tick()` at 30 a second then decides on the
newest filtered lean. How fast the readings really come is set by the serial line and the board, **not measured**.

Which of the board's axes points forward, up and along the ankle depends on how it is mounted: `Mount` says it, and
each sign. **The servo**: the controller's angle is the body's angle against the foot, 0 straight; the servo's 0-180
has its middle at `centre` (90), and `servo_sign` flips it if the servo is mounted the other way round. Both are
assumptions about the build, stated here, not measured.

Nothing here waits: `latest_lean()` takes what has arrived and asks for the next reading if none is on its way;
`send_servo()` queues the command and lets `listen()` send it. A stale reading is given again until a new one comes.
"""
from __future__ import annotations

import importlib
import math
import os
import sys
from dataclasses import dataclass

MPU = 104                       # the MPU-6050's I2C address (0x68)
POWER = 107                     # its power register (0x6B): 0 wakes it
FIRST = 59                      # ACCEL_XOUT_H (0x3B): accelerometer x, y, z, temperature, gyroscope x, y, z follow
BYTES = 14
COUNTS_PER_G = 16384.0          # at ±2 g
GYRO_RANGE = 27                 # GYRO_CONFIG (0x1B)
GYRO_500 = 8                    # its value for ±500 °/s (FS_SEL = 1)
COUNTS_PER_DEG_S = 65.5         # at ±500 °/s
TAU = 0.5                       # seconds: the lean filter's time constant
AXES = {"x": 0, "y": 1, "z": 2}
NEEDS = "needs funground #64 (DEV-26: examples/lessons/board/uno.py), not merged yet"


def load_uno(board_dir: str | None = None):
    """Import core's `uno` module: from `board_dir`, else $FUNGROUND_BOARD_DIR, else wherever Python finds it."""
    where = board_dir or os.environ.get("FUNGROUND_BOARD_DIR")
    if where and where not in sys.path:
        sys.path.insert(0, where)
    try:
        return importlib.import_module("uno")
    except ImportError as error:
        raise ImportError(f"uno_link {NEEDS}: put funground's examples/lessons/board on the path, or set "
                          "FUNGROUND_BOARD_DIR to it") from error


@dataclass(frozen=True)
class Mount:
    """How the MPU-6050 board sits on the stand-in's body: which of its axes points forward, up, and along the
    ankle's axis, and with which sign. The default: x forward, z up, y along the ankle. Change it to match your
    build."""
    forward: str = "x"
    up: str = "z"
    ankle: str = "y"
    forward_sign: int = 1
    up_sign: int = 1
    ankle_sign: int = 1


def _signed(high: int, low: int) -> int:
    value = high << 8 | low
    return value - 65536 if value >= 32768 else value


def reading_from_bytes(data: list[int], mount: Mount = Mount()) -> tuple[float, float]:
    """(lean in degrees, lean speed in degrees a second) from the 14 bytes read from register 59."""
    if len(data) != BYTES:
        raise ValueError(f"an MPU-6050 reading is {BYTES} bytes, not {len(data)}")
    accel = [_signed(data[2 * i], data[2 * i + 1]) / COUNTS_PER_G for i in range(3)]
    gyro = [_signed(data[8 + 2 * i], data[9 + 2 * i]) / COUNTS_PER_DEG_S for i in range(3)]
    forward = mount.forward_sign * accel[AXES[mount.forward]]
    up = mount.up_sign * accel[AXES[mount.up]]
    lean = math.degrees(math.atan2(forward, up))
    return lean, mount.ankle_sign * gyro[AXES[mount.ankle]]


class LeanFilter:
    """The complementary filter: the gyroscope's turn added up, pulled slowly to the accelerometer's lean."""

    def __init__(self, tau: float = TAU):
        self.tau = tau
        self.lean: float | None = None

    def update(self, accelerometer_lean: float, rate: float, dt: float) -> float:
        if self.lean is None:                   # the first reading: nothing to add up yet
            self.lean = accelerometer_lean
        else:
            a = self.tau / (self.tau + dt)
            self.lean = a * (self.lean + rate * dt) + (1 - a) * accelerometer_lean
        return self.lean


class UnoLink:
    """The stand-in controller's `Link` on an `uno.Uno` board running fg_link 2. Neither method waits."""

    def __init__(self, board, servo_pin: int = 9, mount: Mount = Mount(), centre: int = 90, servo_sign: int = 1,
                 tau: float = TAU):
        self.board, self.servo_pin, self.mount = board, servo_pin, mount
        self.centre, self.servo_sign = centre, servo_sign
        self.filter = LeanFilter(tau)
        self.reading: tuple[float, float] | None = None     # (filtered lean, gyroscope rate)
        self.readings = 0                                   # how many have gone through the filter
        self._last_time: float | None = None
        self.problem: str | None = None
        self._seen = 0                          # how much of the board's transcript has been read
        self._asking = False                    # a reading has been asked for and not yet answered
        self._sent: int | None = None
        board.send(f"I2C W {MPU} {POWER} 0")    # wake the MPU-6050 (it starts asleep)
        board.send(f"I2C W {MPU} {GYRO_RANGE} {GYRO_500}")  # ±500 °/s

    def latest_lean(self) -> tuple[float, float] | None:
        """(lean, lean speed) from the newest reading already received, the lean filtered; None before the first.
        Never waits for a fresh one. Call it faster than tick() decides: every new reading goes through the filter."""
        self.board.listen()
        for when, direction, text in self.board.transcript[self._seen:]:
            words = text.split()
            if direction == "<" and words[:2] == ["I2C", str(MPU)]:
                self._asking = False
                try:
                    raw_lean, rate = reading_from_bytes([int(w) for w in words[2:]], self.mount)
                    dt = 0.0 if self._last_time is None else max(0.0, when - self._last_time)
                    self._last_time = when
                    self.reading = (self.filter.update(raw_lean, rate, dt), rate)
                    self.readings += 1
                except ValueError as error:
                    self.problem = f"the lean sensor's reading was not understood: {error}"
            elif direction == "<" and words[:3] == ["ERR", "I2C", "R"]:
                self._asking = False
                self.problem = f"the lean sensor did not answer: {text}"
        self._seen = len(self.board.transcript)
        if not self._asking:
            self.board.send(f"I2C R {MPU} {BYTES} {FIRST}")
            self._asking = True
            self.board.listen()                 # sends it now (listen() writes what is queued), so its answer
            #                                     can be here by the next tick
        return self.reading

    def servo_angle(self, degrees: float) -> int:
        """The controller's angle (body against foot, 0 straight) as the servo's whole degrees, 0 to 180."""
        return max(0, min(180, round(self.centre + self.servo_sign * degrees)))

    def send_servo(self, degrees: float) -> None:
        """Queue the servo angle (only when its whole number changes) and let listen() send it. Never waits."""
        angle = self.servo_angle(degrees)
        if angle != self._sent:
            self.board.send(f"SERVO {self.servo_pin} {angle}")
            self._sent = angle
        self.board.listen()
