"""The fixed-step clock both worlds share (FP-ADR-0003, as the maintainer's clock decision Q3 settles it).

  * `time` is `steps × step_size`, counted from the last reset (or the last time `time` or `step_size` was set),
    never a running sum: after an hour at 1/60 s a sum is about 10⁻¹⁰ s off, and two worlds that took the same steps
    must say the same time.
  * `update(seconds)` adds the frame's time (× `speed`) to an accumulator, caps it at `MAX_STEPS_PER_UPDATE` steps
    **before** stepping, and steps while it holds at least a step (less 10⁻⁹ s, so 1/60 + 1/60 + 1/60 is 3 steps).
    Time cut by the cap is not lost silently: `dropped_seconds` counts it.
  * Paused (`running` False), `update()` empties the accumulator and draws the latest step (alpha 1), so nothing
    jumps when it runs again. `step()` still takes one step.

On core's simulation clock (FP-85; core's ADR-013, `funground.core_contracts.Clock`), a world is a **domain**: `world.join(clock)`
adds it, the clock calls `advance_to(t)` and `publish()` at each of its steps, and drawing blends by the clock's
alpha. The clock keeps one step size for the whole run and owns time, so while joined, setting `step_size` or
`time`, and `update()`, `step()`, `reset()` and `restore()`, refuse with a sentence saying what to do instead.
A world on its own keeps them all. A joined world's `reset()` works once its clock is back at step 0 (a clock
reset calls each domain's `reset()`); before that it refuses and points to the clock.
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
        self._own_alpha = 1.0
        self._scene_clock = None        # core's Clock, once joined (FP-85)
        self.on_step = None             # called before every fixed step: a controller's place (FP-88)
        self._drives = []               # motors and servos with real limits, driven every fixed step (FP-90)

    @property
    def _alpha(self) -> float:
        """How far between the last two steps to draw: the scene clock's, once joined."""
        return self._scene_clock.alpha if self._scene_clock is not None else self._own_alpha

    @_alpha.setter
    def _alpha(self, value: float) -> None:
        self._own_alpha = value

    @property
    def time(self) -> float:
        """Simulated seconds since the start or the last reset: steps × step_size."""
        return self._time_at + (self.steps - self._steps_at) * self._step_size

    @time.setter
    def time(self, value: float) -> None:
        self._refuse_on_clock("set time", "the scene's clock owns time: it moves only as the clock steps")
        self._time_at, self._steps_at = float(value), self.steps

    @property
    def step_size(self) -> float:
        """Seconds of simulated time in one step. Changing it keeps `time` where it is."""
        return self._step_size

    @step_size.setter
    def step_size(self, value: float) -> None:
        if value <= 0:
            raise ValueError("step_size must be above 0")
        self._refuse_on_clock("change step_size", f"the scene's clock keeps one step for the whole run, "
                                                  f"{self._step_size:g} s")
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
            self._hooked_step(remember=self._waiting < 2 * h - TOLERANCE)
            self._waiting -= h
            steps += 1
        self._alpha = min(1.0, max(0.0, self._waiting / h))
        return steps

    def _hooked_step(self, remember: bool = False) -> None:
        """One fixed step: motors and servos set their speed and torque (FP-90), then `on_step` (FP-88), then the
        step. Thrust and twist given in on_step act for this step only."""
        h = self._step_size
        for drive in self._drives:
            drive._before(h)
        if self.on_step is not None:
            self.on_step()
        self._step(remember=remember)
        for drive in self._drives:
            drive._after(h)
        if self.on_step is not None:
            for body in self._bodies:
                body._clear_pending()

    # ---- a domain of core's simulation clock (FP-85; core's ADR-P2)
    @property
    def clock(self):
        """The scene's clock this world joined, or None while it keeps its own time."""
        return self._scene_clock

    def join(self, clock) -> None:
        """Step with the scene's clock from now on (core's ADR-P2): the clock calls advance_to() and publish().

        The clock's step must be this world's step_size. The world's time becomes the clock's.
        """
        if self._scene_clock is clock:
            return
        if self._scene_clock is not None:
            raise RuntimeError("this world is already on a scene's clock; a world steps with one clock only")
        if not all(hasattr(clock, name) for name in ("add", "h", "t", "alpha")):
            raise TypeError(f"join() takes the scene's clock (add, h, t, alpha); {type(clock).__name__} is not one")
        if abs(clock.h - self._step_size) > TOLERANCE * 1e-3:
            raise ValueError(f"this world steps {self._step_size:g} s and the clock {clock.h:g} s: make the world "
                             f"with step_size={clock.h!r} so the two agree")
        self._time_at, self._steps_at = float(clock.t), self.steps
        self._waiting = 0.0
        clock.add(self)
        self._scene_clock = clock

    def advance_to(self, t: float) -> None:
        """The scene's clock's call: take the steps that bring this world's time to t (one, on the clock's lattice)."""
        while self.time < t - TOLERANCE:
            self._hooked_step(remember=True)
            self._after_steps(1)
        self._own_alpha = 1.0

    def publish(self) -> dict:
        """What this world says at the clock's step: its time and steps, and where each named body is."""
        return {"time": self.time, "steps": self.steps, **self._named_poses()}

    def _refuse_reset_on_clock(self) -> None:
        """A joined world resets when its clock has: core's working default is a Clock.reset() that puts t and n
        back to 0, then calls reset() on every domain (coordination, 16 Dec). Before that, the world refuses."""
        if self._scene_clock is not None and self._scene_clock.n != 0:
            self._refuse_on_clock("reset() on its own", "the scene's clock owns time, and it does not go back",
                                  "reset the clock, which resets every world on it")

    def _refuse_on_clock(self, what: str, why: str, instead: str = "") -> None:
        if self._scene_clock is not None:
            raise RuntimeError(f"this world is on the scene's clock, so it cannot {what}: {why}"
                               + (f"; {instead}" if instead else ""))
