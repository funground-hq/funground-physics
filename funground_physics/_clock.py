"""The fixed-step clock both worlds share (FP-ADR-0003, as the maintainer's clock decision Q3 settles it).

  * `time` is `steps × step_size`, counted from the last reset (or the last time `time` or `step_size` was set),
    never a running sum: after an hour at 1/60 s a sum is about 10⁻¹⁰ s off, and two worlds that took the same steps
    must say the same time.
  * `update(seconds)` adds the frame's time (× `speed`) to an accumulator, caps it at `MAX_STEPS_PER_UPDATE` steps
    **before** stepping, and steps while it holds at least a step (less 10⁻⁹ s, so 1/60 + 1/60 + 1/60 is 3 steps).
    Time cut by the cap is not lost silently: `dropped_seconds` counts it.
  * Paused (`running` False), `update()` empties the accumulator and draws the latest step (alpha 1), so nothing
    jumps when it runs again. `step()` still takes one step.
"""
from __future__ import annotations

MAX_STEPS_PER_UPDATE = 8        # after a long pause (a dragged window), catch up at most this much
TOLERANCE = 1e-9                # seconds: a step is due when the accumulator is this close to one


class FixedClock:
    """Mixed into World (2D) and World (3D). They give `_step(remember)` and `_clear_pending()`."""

    def _start_clock(self, step_size: float) -> None:
        self._step_size = float(step_size)
        self.steps = 0                  # fixed steps taken since the start or the last reset
        self._steps_at = 0              # time = _time_at + (steps - _steps_at) × step_size
        self._time_at = 0.0
        self._waiting = 0.0             # the accumulator: real seconds not yet stepped
        self.dropped_seconds = 0.0      # simulated seconds the catch-up cap cut, since the last reset
        self._alpha = 1.0

    @property
    def time(self) -> float:
        """Simulated seconds since the start or the last reset: steps × step_size."""
        return self._time_at + (self.steps - self._steps_at) * self._step_size

    @time.setter
    def time(self, value: float) -> None:
        self._time_at, self._steps_at = float(value), self.steps

    @property
    def step_size(self) -> float:
        """Seconds of simulated time in one step. Changing it keeps `time` where it is."""
        return self._step_size

    @step_size.setter
    def step_size(self, value: float) -> None:
        if value <= 0:
            raise ValueError("step_size must be above 0")
        self._time_at, self._steps_at = self.time, self.steps
        self._step_size = float(value)

    def _reset_clock(self) -> None:
        self.steps, self._steps_at, self._time_at = 0, 0, 0.0
        self._waiting, self.dropped_seconds, self._alpha = 0.0, 0.0, 1.0

    def _set_clock(self, time: float, steps: int) -> None:
        """Put the clock back to a snapshot's time and steps; nothing is waiting."""
        self.steps = int(steps)
        self.time = time
        self._waiting, self._alpha = 0.0, 1.0

    def _advance(self, seconds: float) -> int:
        """update()'s clock: the steps this frame's seconds pay for. Returns how many were taken."""
        if not self.running:
            self._waiting, self._alpha = 0.0, 1.0
            return 0
        h = self._step_size
        wanted = self._waiting + max(seconds, 0.0) * self.speed
        cap = MAX_STEPS_PER_UPDATE * h
        if wanted > cap:
            self.dropped_seconds += wanted - cap
        self._waiting = min(wanted, cap)
        steps = 0
        while self._waiting >= h - TOLERANCE:
            self._step(remember=self._waiting < 2 * h - TOLERANCE)
            self._waiting -= h
            steps += 1
        self._alpha = min(1.0, max(0.0, self._waiting / h))
        return steps
