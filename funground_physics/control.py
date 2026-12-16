"""Controllers: on-off, proportional and PID, each recording its error at every step (FP-88, the portfolio's PHY-14).

A controller turns "where it is" into "how hard to push", to bring it to a target:

    error = target - measured                       how far off it is now
    on-off        push fully one way or the other   (a thermostat)
    proportional  push = kp × error                 (harder the further off)
    PID           push = kp × error + ki × (error added up over time) + kd × (how fast it is changing)

    from funground_physics.control import PID

    lift = PID(target=2.0, kp=40, ki=20, kd=12, limits=(0, 30))
    world.on_step = lambda: block.thrust(0, -lift(height(block), world.step_size) * world.scale)

Every call records a `Reading` (step, time, measured, error, output) in `controller.record`, so the error can be
plotted (example 23) and `summary()` says how it went: the overshoot, when it settled, and the error left over.
Plain Python, no physics: it works for 2D, 3D, or anything else measured at a fixed step.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Reading:
    step: int           # 1 for the first call
    time: float         # seconds: step × dt at a fixed step
    measured: float
    error: float        # target - measured
    output: float       # what the controller gave, after its limits


class Controller:
    """What every controller shares: the target, the limits, the record, and the summary."""

    def __init__(self, target: float = 0.0, limits: tuple[float, float] | None = None) -> None:
        if limits is not None and not limits[0] < limits[1]:
            raise ValueError(f"limits are (lowest, highest), lowest first: {limits!r}")
        self.target = float(target)
        self.limits = limits
        self.record: list[Reading] = []

    def __call__(self, measured: float, dt: float) -> float:
        """The output for this step, given where it is now and the step's length in seconds."""
        if not dt > 0:
            raise ValueError(f"a step lasts more than 0 seconds (dt is {dt!r})")
        error = self.target - measured
        raw = self._output(error, measured, dt)
        output = self._clamp(raw)
        self._after(raw, output, error, dt)
        n = len(self.record) + 1
        self.record.append(Reading(n, n * dt, float(measured), error, output))
        return output

    def reset(self) -> None:
        """Forget the record and anything remembered (the PID's sum and last measurement)."""
        self.record = []

    @property
    def errors(self) -> list[float]:
        return [r.error for r in self.record]

    def summary(self, band: float = 0.02) -> dict:
        """How it went, from the record. `band`: settled means within this share of the starting error.

        overshoot      how far it went past the target, as a share of the starting error (0: never passed it)
        steady_error   the mean error over the last tenth of the record: what the controller leaves over
        settled_at     the time after which the error stayed within the band of steady_error: when it stopped
                       changing, on the target or not (None: it was still changing at the end)
        """
        if not self.record:
            return {"overshoot": None, "settled_at": None, "steady_error": None}
        start = self.record[0].error
        size = abs(start) or 1.0
        past = [-r.error * math.copysign(1, start) for r in self.record] if start else [0.0]
        overshoot = max(0.0, max(past)) / size
        tail = self.record[-max(1, len(self.record) // 10):]
        steady = sum(r.error for r in tail) / len(tail)
        settled_at = None
        for r in reversed(self.record):
            if abs(r.error - steady) > band * size:
                break
            settled_at = r.time
        if settled_at is not None and settled_at >= tail[0].time:      # only within the tail: too soon to say
            settled_at = None
        return {"overshoot": overshoot, "settled_at": settled_at, "steady_error": steady}

    # ---- for subclasses
    def _output(self, error: float, measured: float, dt: float) -> float:
        raise NotImplementedError

    def _after(self, raw: float, output: float, error: float, dt: float) -> None:
        """After clamping: a PID uses it to stop adding up while the output is held at a limit."""

    def _clamp(self, value: float) -> float:
        if self.limits is None:
            return value
        return min(max(value, self.limits[0]), self.limits[1])


class OnOff(Controller):
    """Fully on below the target, fully off above it: a thermostat. `band` stops it chattering: it switches on
    only when the error is above band / 2, and off only when it is below -band / 2."""

    def __init__(self, target: float = 0.0, on: float = 1.0, off: float = 0.0, band: float = 0.0) -> None:
        super().__init__(target, None)
        self.on, self.off, self.band = float(on), float(off), float(band)
        self._state = False

    def _output(self, error: float, measured: float, dt: float) -> float:
        if error > self.band / 2:
            self._state = True
        elif error < -self.band / 2:
            self._state = False
        return self.on if self._state else self.off

    def reset(self) -> None:
        super().reset()
        self._state = False


class Proportional(Controller):
    """Push in proportion to the error: output = kp × error (+ `bias`, a steady push given by hand).

    Against a steady load (gravity), it settles short of the target: it needs some error to push at all."""

    def __init__(self, target: float = 0.0, kp: float = 1.0, bias: float = 0.0,
                 limits: tuple[float, float] | None = None) -> None:
        super().__init__(target, limits)
        self.kp, self.bias = float(kp), float(bias)

    def _output(self, error: float, measured: float, dt: float) -> float:
        return self.kp * error + self.bias


class PID(Controller):
    """Proportional, integral, derivative: output = kp × error + ki × (sum of error × dt) + kd × d(error)/dt.

    * The integral removes the error a proportional controller leaves against a steady load.
    * The derivative is taken of the **measurement**, not the error, so changing the target does not kick it.
    * While the output is held at a limit, the integral stops growing in that direction (anti-windup), so it
      does not overshoot for a long time after.
    """

    def __init__(self, target: float = 0.0, kp: float = 1.0, ki: float = 0.0, kd: float = 0.0,
                 limits: tuple[float, float] | None = None) -> None:
        super().__init__(target, limits)
        self.kp, self.ki, self.kd = float(kp), float(ki), float(kd)
        self.integral = 0.0
        self._last: float | None = None
        self._pending = 0.0

    def _output(self, error: float, measured: float, dt: float) -> float:
        rate = 0.0 if self._last is None else -(measured - self._last) / dt      # d(error)/dt, target held
        self._last = measured
        self._pending = error * dt
        return self.kp * error + self.ki * (self.integral + self._pending) + self.kd * rate

    def _after(self, raw: float, output: float, error: float, dt: float) -> None:
        held_high = raw > output and self._pending > 0
        held_low = raw < output and self._pending < 0
        if not (held_high or held_low):
            self.integral += self._pending

    def reset(self) -> None:
        super().reset()
        self.integral, self._last, self._pending = 0.0, None, 0.0


__all__ = ["Controller", "OnOff", "PID", "Proportional", "Reading"]
