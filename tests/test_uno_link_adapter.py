"""FP-115: the stand-in controller's Link on core's uno module (fg_link 2). Needs funground #64 (DEV-26), not merged:
skipped when its uno.py cannot be imported. Set FUNGROUND_BOARD_DIR to funground's examples/lessons/board to run it.
A fake board answers as fg_link 2 does; no real board."""
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "examples" / "controllers"))

from uno_link import BYTES, LeanFilter, Mount, UnoLink, load_uno, reading_from_bytes  # noqa: E402

from funground_physics.stand_in_controller import Controller, tick  # noqa: E402

try:
    uno = load_uno()
except ImportError as error:
    pytest.skip(str(error), allow_module_level=True)

FILE = ROOT / "examples" / "controllers" / "stand_in.json"
CAPS = "CAPS DOUT DIN AIN PWM TONE SERVO WATCH PULSE SHIFT STEP DHT I2C COUNT"


def frame(lean_deg, rate_deg_s):
    """The 14 bytes an MPU-6050 gives from register 59 for this lean (x forward, z up) and rate (about y)."""
    words = [round(16384 * math.sin(math.radians(lean_deg))), 0, round(16384 * math.cos(math.radians(lean_deg))),
             0, 0, round(65.5 * rate_deg_s), 0]
    out = []
    for w in words:
        w &= 0xFFFF
        out += [w >> 8, w & 0xFF]
    return out


class FakeBoard:
    """A cable to a board running fg_link 2: each command's reply is ready at the next read, as on the bench."""

    def __init__(self, answers=True):
        self.out = b"READY uno fg_link 2\n"
        self.answers = answers
        self.sensor = frame(0, 0)
        self.commands = []

    @property
    def in_waiting(self):
        return len(self.out)

    def read(self, n):
        data, self.out = self.out[:n], self.out[n:]
        return data

    def write(self, data):
        line = data.decode().strip()
        self.commands.append(line)
        if not self.answers:
            return
        words = line.split()
        if line == "HELLO":
            reply = "UNO fg_link 2"
        elif line == "CAPS":
            reply = CAPS
        elif words[:2] == ["I2C", "W"]:
            reply = f"OK I2C W {words[2]} {len(words) - 3}"
        elif words[:2] == ["I2C", "R"]:
            reply = "I2C " + words[2] + " " + " ".join(map(str, self.sensor))
        else:
            reply = "OK " + line
        self.out += (reply + "\n").encode()


def test_a_reading_is_decoded_from_the_mpu_6050s_bytes():
    lean, rate = reading_from_bytes(frame(10.0, 20.0))
    assert lean == pytest.approx(10.0, abs=0.01) and rate == 20.0
    assert reading_from_bytes(frame(0.0, 360.0))[1] == 360.0          # a snap, inside ±500 °/s
    lean, rate = reading_from_bytes(frame(-7.5, -45.0))
    assert lean == pytest.approx(-7.5, abs=0.01) and rate == pytest.approx(-45.0, abs=0.01)
    flipped = reading_from_bytes(frame(10.0, 20.0), Mount(forward_sign=-1, ankle_sign=-1))
    assert flipped[0] == pytest.approx(-10.0, abs=0.01) and flipped[1] == -20.0
    with pytest.raises(ValueError, match=f"{BYTES} bytes, not 3"):
        reading_from_bytes([1, 2, 3])


def test_the_controller_drives_the_servo_through_the_board():
    cable = FakeBoard()
    board = uno.Uno(cable, now=lambda: 0.0)
    link, controller, alone = UnoLink(board), Controller.load(str(FILE)), Controller.load(str(FILE))
    cable.sensor = frame(4.0, -30.0)
    assert tick(controller, link) is None             # the first reading is asked for, not waited for
    servo = tick(controller, link)                    # it has arrived: one decision, sent
    expected = alone.step(*reading_from_bytes(frame(4.0, -30.0)))
    assert servo == expected
    board.listen()
    assert f"SERVO 9 {round(90 + expected)}" in cable.commands
    assert cable.commands[:4] == ["HELLO", "CAPS", "I2C W 104 107 0", "I2C W 104 27 8"]   # awake, ±500 °/s
    assert board.problem is None and link.problem is None


def test_nothing_waits_on_a_board_that_does_not_answer():
    cable = FakeBoard(answers=False)
    board = uno.Uno(cable, now=lambda: 0.0)
    link = UnoLink(board)
    for _ in range(20):
        assert link.latest_lean() is None
    board.listen()
    assert cable.commands.count("I2C R 104 14 59") == 1   # one reading asked for, not one a frame


def test_the_servo_angle_is_centred_clamped_and_can_be_flipped():
    board = uno.Uno(FakeBoard(), now=lambda: 0.0)
    link = UnoLink(board)
    assert [link.servo_angle(d) for d in (0.0, 12.4, -12.6, 200.0)] == [90, 102, 77, 180]
    assert UnoLink(board, servo_sign=-1).servo_angle(12.4) == 78


def test_the_lean_filter_follows_the_gyroscope_fast_and_the_accelerometer_slowly():
    f = LeanFilter(tau=0.5)
    assert f.update(3.0, 0.0, 0.0) == 3.0                             # the first reading: the accelerometer's
    for _ in range(300):                                              # 1 s of 300 Hz: the body turns 100 °/s ...
        lean = f.update(30.0, 100.0, 1 / 300)                         # ... while a swing shakes the accelerometer
    assert 3.0 + 100.0 * 0.4 < lean < 3.0 + 100.0                     # mostly the gyroscope's turn
    for _ in range(1500):                                             # 5 s still: back to the accelerometer
        lean = f.update(5.0, 0.0, 1 / 300)
    assert lean == pytest.approx(5.0, abs=0.01)


def test_polled_faster_than_it_decides_every_reading_goes_through_the_filter():
    clock = [0.0]
    cable = FakeBoard()
    board = uno.Uno(cable, now=lambda: clock[0])
    link, controller = UnoLink(board), Controller.load(str(FILE))
    cable.sensor = frame(0.0, 60.0)                                   # turning at 60 °/s, the accelerometer level
    decisions = 0
    for step in range(1, 301):                                        # 1 s: polled at 300 Hz, decided at 30 Hz
        clock[0] = step / 300
        link.latest_lean()
        if step % 10 == 0 and tick(controller, link) is not None:
            decisions += 1
    assert link.readings >= 250 and decisions == 30
    lean, rate = link.reading
    assert rate == 60.0 and 10.0 < lean < 60.0                        # the turn, held back by the accelerometer
    assert link.problem is None and board.problem is None
