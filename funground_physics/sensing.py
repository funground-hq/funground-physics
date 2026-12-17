"""Simulated sensors for 2D worlds: distance, touch, tilt and wheel turns (PHY-16).

A real sensor is not a perfect window on the world. Each one here says, with figures, what stands between the world
and its reading, as circuits' sensors do (CIR-16, funground-circuits `sensing.py`):

- **its range**: past its limits a reading stops the way the real part's does. Always on, because a real sensor
  never reads past its range;
- **its noise**: two readings of the same thing differ a little. Off by default (`noise=True` turns it on);
- **its response**: some parts measure only every so often (`respond=True`). Off by default.

Each figure is labelled `datasheet` (its maker's sheet says so) or `typical` (what such parts usually do, or what is
assumed when no sheet gives it). Where a real part exists, its figures are the ones circuits uses, so the same sensor
reads alike in both libraries:

    sensor              the real part                 range                      noise (noise=True)
    DistanceSensor      HC-SR04 ultrasonic            2 to 400 cm, else None     0.3 cm rms; respond: every 60 ms
    TiltSensor          MPU-6050 (GY-521)             ±2 g and ±250 °/s          6.4 mg and 0.08 °/s rms
    TouchSensor         a small lever microswitch     pressed from 0.5 N         its bounce is shorter than a step
    WheelSensor         a 20-slot wheel in a slot     counts edges, both ways    the beam's edge, 0.5° rms

Noise is drawn from `seed`, one draw for each step of the world (the same however often a step is read), with exact
arithmetic, so a seed gives the same noise on every machine. Each sensor adds its lines to `world.assumptions()`.

    from funground_physics.sensing import DistanceSensor
    eyes = DistanceSensor(car, 60, 0)                 # on the car, 60 px ahead of its centre, looking forward
    eyes.read()                                       # centimetres to the nearest thing ahead, or None: no echo
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

from . import _box2d as engine
from .honest import Assumption, Value

LABELS = ("datasheet", "typical")


@dataclass(frozen=True)
class Figure:
    """One number a sensor's model uses: its value and unit, `datasheet` or `typical`, and where it comes from."""
    value: float
    unit: str
    label: str
    source: str

    def __post_init__(self):
        if self.label not in LABELS:
            raise ValueError(f"a figure is datasheet or typical, not {self.label!r}")


def saturate(value: float, low: float, high: float) -> float:
    """`value` kept between `low` and `high`: a reading past a sensor's range stops at its edge."""
    return min(high, max(low, value))


class Noise:
    """Near-Gaussian noise from a seed: one draw for each step of the world, the same for every look at that step.

    The sum of 12 uniform draws, less 6 (mean 0, standard deviation 1, never past ±6): exact arithmetic, so the same
    seed gives the same noise on every machine, as the 2D world's own runs do."""

    def __init__(self, seed: int = 0):
        self.rng = random.Random(f"sensor noise {seed}")
        self.step: int | None = None
        self.draws: tuple[float, ...] = ()

    def at(self, step: int, *rms: float) -> tuple[float, ...]:
        if step != self.step:
            self.draws = tuple(sum(self.rng.random() for _ in range(12)) - 6.0 for _ in rms)
            self.step = step
        return tuple(d * r for d, r in zip(self.draws, rms))


class _Sensor:
    """What every sensor shares: its body, where it sits on it, its world and its noise."""
    kind = "sensor"
    part = ""

    def __init__(self, body, x: float = 0.0, y: float = 0.0, *, noise: bool = False, seed: int = 0,
                 name: str | None = None):
        self.body, self.world = body, body._world
        self.offset = (float(x), float(y))
        self.noise, self.seed = bool(noise), seed
        self._noise = Noise(seed)
        self.name = name or f"{self.kind} on {body.name or 'a body'}"
        self.world._sensors.append(self)

    def remove(self) -> None:
        """Take it off: the world stops telling it about steps, and its lines go."""
        if self in self.world._sensors:
            self.world._sensors.remove(self)

    def _after_step(self) -> None:
        """Called by the world after each step, for sensors that must see every one."""

    def lines(self) -> list[Assumption]:
        return []

    def _line(self, label: str, text: str, *values: Value) -> Assumption:
        return Assumption("model", label, text, values, self.name)


# ---- distance: an HC-SR04 ultrasonic sensor ---------------------------------------------------------------------
HC_SR04 = {
    "min_cm": Figure(2.0, "cm", "datasheet", "HC-SR04: 2 cm to 400 cm"),
    "max_cm": Figure(400.0, "cm", "datasheet", "HC-SR04: 2 cm to 400 cm"),
    "noise_cm": Figure(0.3, "cm rms", "typical", "its datasheet's 3 mm accuracy, taken as the noise (as circuits)"),
    "cycle": Figure(0.060, "s", "datasheet", "HC-SR04: a measurement cycle of over 60 ms"),
    "beam": Figure(15.0, "°", "datasheet", "HC-SR04: a measuring angle of 15°"),
}


class DistanceSensor(_Sensor):
    """An HC-SR04 ultrasonic distance sensor on `body`, at (`x`, `y`) pixels from its centre (before it turns),
    looking along `angle` degrees from the body's own forward (its +x; clockwise positive, as body.angle).

    `read()` is the distance in centimetres to the nearest other body along its line of sight, or None when nothing is
    in its range of 2 to 400 cm: nearer or further, no echo comes back, as with a real one. `noise=True` makes each
    measurement wander by 0.3 cm rms; `respond=True` measures only every 60 ms (its datasheet's cycle) and gives the
    last measurement in between. Off by default: exact, every step. `ignore` lists bodies it does not see (its own
    body is never seen)."""
    kind = "distance sensor"
    part = "HC-SR04"
    FIGURES = HC_SR04

    def __init__(self, body, x: float = 0.0, y: float = 0.0, angle: float = 0.0, *, noise: bool = False,
                 respond: bool = False, seed: int = 0, ignore=(), name: str | None = None):
        super().__init__(body, x, y, noise=noise, seed=seed, name=name)
        self.angle = float(angle)
        self.respond = bool(respond)
        self.ignore = list(ignore)
        self._last: tuple[float, float | None] | None = None        # (time measured, centimetres or None)

    def where(self) -> tuple[float, float, float, float]:
        """Where it is and where it looks now: (x, y, end x, end y), the end one range-and-a-bit ahead."""
        x, y = self.body.point(*self.offset)
        reach = self.FIGURES["max_cm"].value / 100 * self.world.scale * 1.1
        a = math.radians(self.body.angle + self.angle)
        return x, y, x + reach * math.cos(a), y + reach * math.sin(a)

    def distance(self) -> float | None:
        """The true distance to the nearest thing ahead, in centimetres (or None: nothing within reach), with no
        range, noise or cycle: what a perfect sensor would say."""
        x, y, ex, ey = self.where()
        for hit in self.world.ray(x, y, ex, ey, all=True):
            if hit.body is not self.body and hit.body not in self.ignore:
                return hit.distance / self.world.scale * 100
        return None

    def read(self) -> float | None:
        """Centimetres to the nearest thing ahead, as the HC-SR04 measures it; None when nothing is in its range."""
        now = self.world.time
        if self.respond and self._last is not None and now - self._last[0] < self.FIGURES["cycle"].value - 1e-9:
            return self._last[1]
        cm = self.distance()
        if cm is not None and self.noise:
            cm += self._noise.at(self.world.steps, self.FIGURES["noise_cm"].value)[0]
        if cm is not None and not self.FIGURES["min_cm"].value <= cm <= self.FIGURES["max_cm"].value:
            cm = None
        self._last = (now, cm)
        return cm

    def lines(self) -> list[Assumption]:
        F = self.FIGURES
        out = [self._line("datasheet", f"an {self.part}: it measures from {F['min_cm'].value:g} to "
                          f"{F['max_cm'].value:g} cm; nearer or further no echo comes back, and it reads nothing",
                          Value("min", F["min_cm"].value, "cm", F["min_cm"].source),
                          Value("max", F["max_cm"].value, "cm", F["max_cm"].source)),
               self._line("simplified", f"it looks along one line; a real one hears echoes from a cone of about "
                          f"{F['beam'].value:g}°, and soft or slanted things send little sound back",
                          Value("cone", F["beam"].value, "°", F["beam"].source))]
        if self.noise:
            out.append(self._line("typical", f"each measurement is off by {F['noise_cm'].value:g} cm rms",
                                  Value("noise", F["noise_cm"].value, "cm", F["noise_cm"].source)))
        if self.respond:
            out.append(self._line("datasheet", f"it measures every {F['cycle'].value * 1000:g} ms and gives the last "
                                  "measurement in between",
                                  Value("cycle", F["cycle"].value * 1000, "ms", F["cycle"].source)))
        return out


# ---- tilt: an MPU-6050's accelerometer and gyroscope --------------------------------------------------------------
MPU_6050 = {
    "accel_range": Figure(2.0, "g", "datasheet", "MPU-6050: ±2 g at power-up (AFS_SEL 0), 16384 counts a g"),
    "accel_counts": Figure(16384.0, "counts/g", "datasheet", "MPU-6050 register map: AFS_SEL 0"),
    "gyro_range": Figure(250.0, "°/s", "datasheet", "MPU-6050: ±250 °/s at power-up (FS_SEL 0), 131 counts per °/s"),
    "gyro_counts": Figure(131.0, "counts per °/s", "datasheet", "MPU-6050 register map: FS_SEL 0"),
    "accel_noise": Figure(400e-6 * math.sqrt(260), "g rms", "datasheet",
                          "MPU-6050: 400 µg/√Hz over its 260 Hz bandwidth at power-up (as circuits)"),
    "gyro_noise": Figure(0.005 * math.sqrt(256), "°/s rms", "datasheet",
                         "MPU-6050: 0.005 °/s/√Hz over its 256 Hz bandwidth at power-up (as circuits)"),
}
GYRO_RANGES = {250: 131.0, 500: 65.5, 1000: 32.8, 2000: 16.4}         # register 27 (FS_SEL 0 to 3)
ACCEL_RANGES = {2: 16384.0, 4: 8192.0, 8: 4096.0, 16: 2048.0}         # register 28 (AFS_SEL 0 to 3)
G = 9.80665                                                           # m/s²: one g


class TiltSensor(_Sensor):
    """An MPU-6050 on `body`, at (`x`, `y`) pixels from its centre: an accelerometer, which feels gravity and every
    push, and a gyroscope, which feels how fast it turns. In 2D it reads the two in the plane.

    `read()` is (tilt in degrees, turning in degrees a second), both clockwise as body.angle: the tilt from the
    accelerometer alone, atan2 of what it feels forward and up (right when still; wrong while it is pushed about), the
    turning from the gyroscope. `acceleration()` is what the accelerometer feels, in g, (forward, up).

    Its ranges saturate as the real part's counts do: ±250 °/s and ±2 g at power-up; `gyro_range` (250, 500, 1000 or
    2000) and `accel_range` (2, 4, 8 or 16) set them as its registers 27 and 28 do. `noise=True` adds its datasheet
    noise at power-up's bandwidth (6.4 mg and 0.08 °/s rms). Off by default: exact."""
    kind = "tilt sensor"
    part = "MPU-6050"
    FIGURES = MPU_6050

    def __init__(self, body, x: float = 0.0, y: float = 0.0, *, gyro_range: int = 250, accel_range: int = 2,
                 noise: bool = False, seed: int = 0, name: str | None = None):
        if gyro_range not in GYRO_RANGES or accel_range not in ACCEL_RANGES:
            raise ValueError(f"gyro_range is one of {tuple(GYRO_RANGES)}; accel_range one of {tuple(ACCEL_RANGES)}")
        super().__init__(body, x, y, noise=noise, seed=seed, name=name)
        self.gyro_range, self.accel_range = gyro_range, accel_range
        self._gyro_noise = Noise(f"{seed} gyroscope")
        self._seen: list[tuple[int, float, float]] = []      # (step, x, y) of where it sits, the last three steps

    def _after_step(self) -> None:
        if self._seen and self.world.steps <= self._seen[-1][0]:
            self._seen = []                                  # time went back (a reset): start again
        self._seen = (self._seen + [(self.world.steps, *self.body.point(*self.offset))])[-3:]

    def _counts(self, value: float, per_unit: float) -> float:
        """A reading as its 16-bit counts give it: past -32768 or 32767 counts it stops."""
        return saturate(value * per_unit, -32768, 32767) / per_unit

    def acceleration(self) -> tuple[float, float]:
        """What its accelerometer feels, in g, along the body's (forward, up): gravity's opposite, plus how its own
        place speeds up. How it speeds up is taken from its last three steps (none before then)."""
        w = self.world
        ax = ay = 0.0                                            # m/s², on the screen's axes (y down)
        if len(self._seen) == 3 and self._seen[0][0] == self._seen[2][0] - 2:
            h = w.step_size
            (_, x0, y0), (_, x1, y1), (_, x2, y2) = self._seen
            ax, ay = (x2 - 2 * x1 + x0) / h / h / w.scale, (y2 - 2 * y1 + y0) / h / h / w.scale
        gx, gy = w.gravity                                       # on the screen's axes too: (0, 9.8) is down
        fx, fy = (ax - gx) / G, (ay - gy) / G                    # what it feels: its acceleration less gravity's
        a = math.radians(self.body.angle)                       # clockwise on screen
        forward = fx * math.cos(a) + fy * math.sin(a)            # along the body's +x, turned with it
        up = fx * math.sin(a) - fy * math.cos(a)                 # along the body's -y (its up), turned with it
        if self.noise:
            nx, ny = self._noise.at(w.steps, self.FIGURES["accel_noise"].value, self.FIGURES["accel_noise"].value)
            forward, up = forward + nx, up + ny
        per_g = ACCEL_RANGES[self.accel_range]
        return self._counts(forward, per_g), self._counts(up, per_g)

    def turning(self) -> float:
        """What its gyroscope reads, in degrees a second, clockwise."""
        rate = self.body.spin
        if self.noise:
            rate += self._gyro_noise.at(self.world.steps, self.FIGURES["gyro_noise"].value)[0]
        return self._counts(rate, GYRO_RANGES[self.gyro_range])

    def read(self) -> tuple[float, float]:
        """(tilt, turning): degrees from the accelerometer, and degrees a second from the gyroscope, clockwise."""
        forward, up = self.acceleration()
        return -math.degrees(math.atan2(forward, up)), self.turning()

    def lines(self) -> list[Assumption]:
        F = self.FIGURES
        out = [self._line("datasheet", f"an {self.part}: its gyroscope reads up to ±{self.gyro_range} °/s and its "
                          f"accelerometer up to ±{self.accel_range} g; past them it stops, at the end of its counts",
                          Value("gyroscope range", self.gyro_range, "°/s", F["gyro_range"].source),
                          Value("accelerometer range", self.accel_range, "g", F["accel_range"].source)),
               self._line("simplified", "the tilt is the accelerometer's alone: right when it is still, wrong while "
                          "it is pushed about; a real program filters it with the gyroscope. In 2D it reads only "
                          "turning in the plane, with no offset, no drift and no temperature")]
        if self.noise:
            out.append(self._line("datasheet", f"noise: {F['accel_noise'].value * 1000:.1f} mg and "
                                  f"{F['gyro_noise'].value:.2f} °/s rms, at its power-up bandwidth",
                                  Value("accelerometer noise", F["accel_noise"].value * 1000, "mg",
                                        F["accel_noise"].source),
                                  Value("gyroscope noise", F["gyro_noise"].value, "°/s", F["gyro_noise"].source)))
        return out


# ---- touch: a small lever microswitch -----------------------------------------------------------------------------
MICROSWITCH = {
    "force": Figure(0.5, "N", "typical", "a small lever microswitch (a KW11 kind): sellers give about 0.3 to 1 N; "
                    "assumed"),
    "bounce": Figure(0.005, "s", "typical", "a few milliseconds of contact bounce, typical of small switches"),
}


class TouchSensor(_Sensor):
    """A small lever microswitch on `body`: `read()` is True while something presses the body with at least its
    operating force (0.5 N, typical), as a real switch needs a push to click. `force()` is how hard it is pressed now,
    in newtons, and `touching()` what presses it. `force_needed` changes the operating force.

    Its noise is contact bounce, a few milliseconds: shorter than one step at 60 steps a second, so it is said, not
    modelled. `noise` is accepted for the same call as the other sensors, and changes nothing."""
    kind = "touch sensor"
    part = "microswitch"
    FIGURES = MICROSWITCH

    def __init__(self, body, *, force_needed: float | None = None, ignore=(), noise: bool = False, seed: int = 0,
                 name: str | None = None):
        super().__init__(body, noise=noise, seed=seed, name=name)
        self.force_needed = self.FIGURES["force"].value if force_needed is None else float(force_needed)
        self.ignore = list(ignore)

    def _pressing(self) -> dict:
        found = {}
        for native, impulse in engine.pressing(self.body.native).items():
            other = self.world._body_of(native)
            if other is not None and other not in self.ignore:
                found[other] = impulse / self.world.step_size          # the step's impulse is the force times h
        return found

    def force(self) -> float:
        """How hard it is pressed now, in newtons (in the last step)."""
        return sum(self._pressing().values())

    def touching(self) -> list:
        return list(self._pressing())

    def read(self) -> bool:
        return self.force() >= self.force_needed

    def lines(self) -> list[Assumption]:
        F = self.FIGURES
        typical = abs(self.force_needed - F["force"].value) < 1e-12
        return [self._line("typical" if typical else "simplified",
                           f"a microswitch: pressed from {self.force_needed:g} N, the force a real one needs to click",
                           Value("operating force", self.force_needed, "N",
                                 F["force"].source if typical else "set by the program")),
                self._line("simplified", f"its contact bounce, about {F['bounce'].value * 1000:g} ms, is shorter "
                           f"than a step of {self.world.step_size * 1000:.1f} ms, so it is not modelled",
                           Value("bounce", F["bounce"].value * 1000, "ms", F["bounce"].source),
                           Value("step", self.world.step_size * 1000, "ms"))]


# ---- wheel turns: a slotted wheel in a slot sensor ----------------------------------------------------------------
SLOT_WHEEL = {
    "slots": Figure(20.0, "slots", "typical", "the 20-slot encoder wheel most kits have (as circuits)"),
    "jitter": Figure(0.5, "° rms", "typical", "where the beam's edge falls, give or take: assumed"),
}


class WheelSensor(_Sensor):
    """A slotted wheel turning in a slot sensor (an FC-03 or HC-020K kind): `wheel` turns on `body` (a car's wheel on
    its chassis; `body` None for the world), and the sensor counts each time the beam is cut or let through.

    `read()` is the count since it started: 2 a slot, so 40 a turn with 20 slots. **It cannot tell which way the wheel
    turns**: one beam, so backwards counts up too, as a real one does. `turns()` is the count as turns, and
    `distance(diameter)` as distance rolled. `noise=True` jitters where the beam's edge falls (0.5° rms), so a wheel
    stopped on an edge can count a little; off by default. It looks after every step: a wheel that crosses many slots
    in one step counts them all."""
    kind = "wheel sensor"
    part = "slot sensor"
    FIGURES = SLOT_WHEEL

    def __init__(self, wheel, body=None, *, slots: int | None = None, noise: bool = False, seed: int = 0,
                 name: str | None = None):
        super().__init__(wheel, noise=noise, seed=seed, name=name)
        self.frame = body
        self.slots = int(self.FIGURES["slots"].value if slots is None else slots)
        if self.slots < 1:
            raise ValueError("a wheel has 1 slot or more")
        self.count = 0
        self._turned = 0.0                               # degrees the wheel has turned on its body, signed
        self._edge = self._edge_now()

    def _edge_now(self) -> int:
        half = 360.0 / self.slots / 2
        jitter = self._noise.at(self.world.steps, self.FIGURES["jitter"].value)[0] if self.noise else 0.0
        return math.floor((self._turned + jitter) / half)

    def _after_step(self) -> None:
        spin = self.body.spin - (self.frame.spin if self.frame is not None else 0.0)
        self._turned += spin * self.world.step_size
        edge = self._edge_now()
        self.count += abs(edge - self._edge)
        self._edge = edge

    def read(self) -> int:
        return self.count

    def turns(self) -> float:
        return self.count / (2 * self.slots)

    def distance(self, diameter: float) -> float:
        """How far the wheel has rolled, by the count, in the units of `diameter`."""
        return self.turns() * math.pi * diameter

    def lines(self) -> list[Assumption]:
        F = self.FIGURES
        out = [self._line("typical" if self.slots == F["slots"].value else "simplified",
                          f"a {self.slots}-slot wheel: {2 * self.slots} counts a turn, one beam, so it counts up "
                          "whichever way the wheel turns",
                          Value("slots", self.slots, "", F["slots"].source if self.slots == F["slots"].value
                                else "set by the program"), Value("counts a turn", 2 * self.slots))]
        if self.noise:
            out.append(self._line("typical", f"the beam's edge falls {F['jitter'].value:g}° either way, rms",
                                  Value("jitter", F["jitter"].value, "°", F["jitter"].source)))
        return out
