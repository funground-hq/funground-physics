"""Motors and servos with real limits (FP-90, the portfolio's PHY-13): a top speed, a stall torque and a travel, from a
datasheet and labelled so; a motor that is asked for more than it has stalls, and the world says so.

A plain physics motor turns at any speed with any force you give it. A real one has two limits, on its datasheet:

    stall torque   the most turning force it has, when it is held still          (N·m; sheets often give kgf·cm)
    top speed      how fast it turns with nothing to move                         (°/s; sheets give "s per 60°")

and, between them, the less it is loaded the faster it turns: a straight line on a hobby motor.

    torque it has
    stall ┤╲
          │  ╲          at rest it has all its stall torque;
          │    ╲        at its top speed, none left over
          │      ╲
        0 ┼────────╲──▶ speed
          0     top speed

A servo is a motor with a controller inside: give it an angle, within its travel (the angles it can reach), and it
turns there. Give it a load heavier than its stall torque and it stops short, or is pushed back: it has **stalled**.

    from funground_physics import World
    from funground_physics.motors import SG90

    world = World()
    servo = world.servo(arm, None, x, y, SG90)       # a hinge, driven as an SG90 micro servo would drive it
    servo.target = 45                                # degrees, clockwise; kept inside the servo's travel
    servo.stalled                                    # True while it is stuck at its full torque

Each number says where it comes from, in `world.assumptions()`: a part you have checked against its sheet is labelled
"datasheet"; SG90 and MG996R here are "typical" until someone does. Sheets for the same part differ from seller
to seller (an SG90's stall torque is given as 1.2 to 1.8 kgf·cm): for your own part, use its own sheet, or measure.
Plain Python: the 2D world (Box2D) and the 3D world (MuJoCo) each give it a hinge to drive.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .honest import Assumption, Explanation, Value, sig

KGF_CM = 0.0980665          # newton-metres in a kilogram-force centimetre: 9.80665 N × 0.01 m
STALL_SECONDS = 0.25        # stuck at full torque this long, and it has stalled
NEAR = 2.0                  # degrees: a servo this close to its target has arrived
GAIN = 15.0                 # a servo turns at GAIN × how far it has to go (°/s per °), up to its top speed


@dataclass(frozen=True)
class MotorSpec:
    """One part's limits. `source` says where the numbers come from; `label` is "datasheet" or "typical"."""
    name: str
    stall_torque: float                         # N·m
    top_speed: float                            # degrees a second, with no load
    travel: tuple[float, float] | None = None   # degrees a servo can reach, from its middle; None: turns for ever
    volts: float | None = None
    source: str = ""
    label: str = "datasheet"

    @classmethod
    def from_datasheet(cls, name: str, kgf_cm: float, seconds_per_60: float, travel=None, volts=None,
                       source: str = "", label: str = "datasheet") -> "MotorSpec":
        """The units hobby servo sheets use: stall torque in kgf·cm, speed as seconds to turn 60°."""
        return cls(name, kgf_cm * KGF_CM, 60.0 / seconds_per_60, travel, volts, source, label)

    def torque_at(self, speed: float) -> float:
        """The most torque it has while turning at `speed` (°/s, in the direction it is driving)."""
        return self.stall_torque * min(1.0, max(0.0, 1.0 - speed / self.top_speed))


# Two common hobby servos. Their numbers are TowerPro's figures as commonly published, found by a web search on
# 16 Dec 2026 that quoted copies of the sheets; no datasheet file was read, so they are labelled "typical", not
# "datasheet", until someone checks them against one. Sellers' sheets differ.
UNCHECKED = "not yet checked against a datasheet file"
SG90 = MotorSpec.from_datasheet("SG90 micro servo", 1.8, 0.10, travel=(-90.0, 90.0), volts=4.8,
                                source=f"TowerPro's SG90 figure as commonly published, at 4.8 V; {UNCHECKED}",
                                label="typical")
MG996R = MotorSpec.from_datasheet("MG996R servo", 9.4, 0.17, travel=(-60.0, 60.0), volts=4.8,
                                  source=f"TowerPro's MG996R figure as commonly published, at 4.8 V; {UNCHECKED}",
                                  label="typical")


class _Drive:
    """What a motor and a servo share: the hinge they drive, the limits, the stall watch, the lines."""

    def __init__(self, world, hinge, spec: MotorSpec, name: str | None) -> None:
        if not (spec.stall_torque > 0 and spec.top_speed > 0):
            raise ValueError(f"{spec.name}: a stall torque and a top speed above zero, please")
        self.world, self.hinge, self.spec = world, hinge, spec
        same = sum(1 for d in world._drives if d.spec.name == spec.name)
        self.name = name or (spec.name if not same else f"{spec.name} {same + 1}")
        self.stalled = False
        self._stuck = 0.0
        self._command = 0.0                     # the speed asked of the hinge this step, °/s
        world._drives.append(self)

    # what each world gives (see _Hinge2D and _Hinge3D below)
    @property
    def angle(self) -> float:
        return self.hinge.angle

    @property
    def speed(self) -> float:
        return self.hinge.speed

    @property
    def torque(self) -> float:
        """The torque it used in the last step, N·m."""
        return self.world._drive_torque(self)

    def _wanted_speed(self) -> float:
        raise NotImplementedError

    def _before(self, h: float) -> None:
        """Before each fixed step: the speed it drives at, and the torque it has at the speed it turns now."""
        self._command = max(-self.spec.top_speed, min(self.spec.top_speed, self._wanted_speed()))
        along = self.speed * (1 if self._command >= 0 else -1)
        self.world._drive_set(self, self._command, self.spec.torque_at(along))

    def _after(self, h: float) -> None:
        """After each fixed step: stuck at full torque, short of where it was sent, for STALL_SECONDS: stalled."""
        stuck = (self._asked() and abs(self.torque) >= 0.95 * self.spec.stall_torque
                 and self.speed * (1 if self._command >= 0 else -1) < 0.02 * self.spec.top_speed)
        self._stuck = self._stuck + h if stuck else 0.0
        was, self.stalled = self.stalled, self._stuck >= STALL_SECONDS - 1e-9
        if self.stalled and not was:
            self.world._watch.report(self.world, ("stall", self.name), Explanation(
                "diagnostic", f"it stalled: it has pushed with all its {sig(self.spec.stall_torque)} N·m for "
                f"{sig(STALL_SECONDS)} s without moving on, so its load needs more torque than it has",
                (Value("stall torque", self.spec.stall_torque, "N·m", self.spec.source),
                 Value("seconds", STALL_SECONDS)), self.name, self.world.steps))

    def _asked(self) -> bool:
        return self._command != 0.0

    def lines(self) -> list[Assumption]:
        """What its numbers rest on: where they come from, and the straight line between them."""
        s = self.spec
        where = s.source or ("funground's typical motor" if s.label == "typical" else "nobody said where")
        volts = (Value("volts", s.volts, "V", s.source),) if s.volts and sig(s.volts) in where else ()
        out = [Assumption("model", s.label, f"its top speed, {sig(s.top_speed)} °/s, and its stall torque, "
                          f"{sig(s.stall_torque)} N·m, are from: {where}",
                          (Value("top speed", s.top_speed, "°/s", s.source),
                           Value("stall torque", s.stall_torque, "N·m", s.source)) + volts, self.name),
               Assumption("model", "simplified", "its torque falls in a straight line from all of it at rest to "
                          "none at its top speed; a real motor also warms up, and slows as its battery runs down",
                          (), self.name)]
        if s.travel is not None:
            low, high = s.travel
            out.append(Assumption("model", s.label, f"it reaches from {sig(low)}° to {sig(high)}°, and stops "
                                  "hard at each end", (Value("lowest", low, "°", s.source),
                                                       Value("highest", high, "°", s.source)), self.name))
        return out


class Motor(_Drive):
    """A motor that turns for ever: `power` from -1 (full speed backwards) to 1 (full speed forwards)."""

    def __init__(self, world, hinge, spec: MotorSpec, name: str | None = None) -> None:
        super().__init__(world, hinge, spec, name)
        self.power = 0.0

    def _wanted_speed(self) -> float:
        return max(-1.0, min(1.0, self.power)) * self.spec.top_speed

    def lines(self) -> list[Assumption]:
        return super().lines() + [Assumption("model", "simplified", "its speed is set straight from its power, "
                                             "as if its driver had no limits of its own", (), self.name)]


class Servo(_Drive):
    """A motor with its own controller: set `target`, an angle in degrees, and it turns there within its travel."""

    def __init__(self, world, hinge, spec: MotorSpec, name: str | None = None) -> None:
        super().__init__(world, hinge, spec, name)
        self._target = 0.0

    @property
    def target(self) -> float:
        return self._target

    @target.setter
    def target(self, value: float) -> None:
        low, high = self.spec.travel or (-math.inf, math.inf)
        self._target = max(low, min(high, float(value)))

    @property
    def arrived(self) -> bool:
        return abs(self._target - self.angle) <= NEAR

    def _wanted_speed(self) -> float:
        return GAIN * (self._target - self.angle)

    def _asked(self) -> bool:
        return not self.arrived

    def lines(self) -> list[Assumption]:
        return super().lines() + [Assumption(
            "model", "simplified", f"its controller turns it at {sig(GAIN)} °/s for every degree it has still to "
            "go, up to its top speed; a real servo's is tuned by its maker, and not on the sheet",
            (Value("gain", GAIN, "°/s per °"),), self.name)]
