"""The one-servo stand-in: a stiff printed body on one ankle servo, kept upright when pushed (FP-113).

**Simulation; real hardware not tested.** This is the stand-in that lane B's 3-week outline starts from
(docs/learn/ladder/learning/3_weeks_outline.md): the figure's legs and torso printed as one stiff piece on one SG90
servo at the ankle, tilting forwards and back only. Seen from the side, in 2D:

          ┌──┐
          │  │
          │▪ │  ◀── the lean sensor, at the body block's centre
          │  │  the body: one stiff printed piece, 22 cm tall; masses from solids' parts (funground #60)
          │  │
        ╭─●─╮  ◀── the ankle: an SG90 servo; the agent sets its angle, the body against the foot
       ╰─────╯  the foot: a rocker, its sole an arc of 10 cm radius, rolling on the table

Why a rocker: on a flat foot the stand-in stands by itself, and holding the servo still is about as good as any
controller (measured while designing it, FP-113's notes). On a rocker it falls unless the servo rolls the foot
under it, as a rider balances a unicycle: a real balance task for one servo.

    observation  the body's lean as the sensor reads it (in 30°s), how fast it leans (in 200°/s), and the angle it
                 last asked the servo for (in 60°s)
    action       one number from -1 to 1: the servo's angle, × 60°, the body against the foot
    reward       +1 for every step it stays up; it has fallen when the body leans past 40° or the foot rolls past
                 60° and off its sole
    episode      6 s at most (180 agent steps); pushes at 1, 3 and 5 s, each its seed's size and direction

`gaps` are ways a real stand-in will differ from this one (the outline's table), each a knob. Off (`gaps=None`), the
servo is the typical SG90, exact and at once, the sensor exact and on time, the masses and friction as printed. On
(`gaps=Gaps()`), each episode's seed draws every knob from its range, so a controller trained with them on meets
many slightly different stand-ins, not one: **randomisation**, a usual way to train for hardware not yet measured.
Each range is a guess, not a measurement. `Gaps.scaled(0.5)` halves every range.

Not modelled: the gears' play. A free-swinging horn between the servo and the body changed the result even at
0.001° of play, so that model was wrong, not the stand-in; play stays on the outline's list.

The physics steps 240 times a second (at 60 the light foot rocked on its own) and the agent decides 30 times a
second, every 8 steps.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, fields

from .. import _exact
from .._world2d import World
from ..honest import Assumption, Value
from ..motors import SG90, MotorSpec
from ._env import Environment
from ._envs import ENVIRONMENTS
from ._spaces import Box

PLA = 1.24          # g/cm³: PLA's density, typical (sellers give 1.24 to 1.25)
FILL = 0.3          # how much of a printed part's outline is plastic: walls and about 15% infill; typical, a guess
SG90_GRAMS = 9.0    # an SG90 with its horn, typical
SENSOR_GRAMS = 2.0  # an MPU-6050 board, typical
UNTESTED = "simulation; real hardware not tested"


def printed_grams(length_mm: float, width_mm: float, depth_mm: float) -> float:
    """A printed block's mass, from its outside size: volume × FILL × PLA's density."""
    return length_mm * width_mm * depth_mm / 1000 * FILL * PLA


SOLIDS = "solids' printed parts, funground #60 (commit d7f24bf), at FILL; not weighed"
# The stand-in's parts as solids printed them (funground #60, d7f24bf), at FILL: grams, and the centre of mass in
# millimetres from the ankle, forward (x) and up (z), seen from the side. Each part sits at its centre of mass; its
# own spread is not modelled, except the body's, which is a block.
FOOT_PARTS = (("two runners", 7.8, 0.0, -85.8), ("deck", 4.7, 0.0, -74.5), ("hollow tower", 9.2, 0.0, -44.5),
              ("SG90 bracket", 3.9, 5.5, -6.2),
              ("SG90", SG90_GRAMS, 5.0, -0.1))     # the SG90's place: what #60's whole-figure centre leaves for it
BODY_PART = ("body block", 48.9, 0.0, 95.3)        # 30 wide × 220 tall × 20 thick
# the lean sensor's mount (funground #68, at FILL; not merged): its board's middle at the body block's centre, the
# mount's own centre of mass 66.1 mm above the ankle; put on the body's centre line (its offset forward or back in
# solids' frame is a few millimetres at most)
MOUNT_PART = ("sensor mount", 1.59, 0.0, 66.1)


@dataclass(frozen=True)
class Gaps:
    """Where a real stand-in differs from the simulated one: each knob a range an episode draws from, by its seed.

    A range (low, high) is drawn uniformly; (x, x) is fixed at x. Every range is a guess, labelled typical."""
    servo_speed: tuple[float, float] = (0.7, 1.0)       # × the SG90's top speed: slower loaded, and on a low supply
    servo_torque: tuple[float, float] = (0.67, 1.0)     # × its stall torque: sheets give 1.2 to 1.8 kgf·cm
    dead_band: tuple[float, float] = (0.0, 1.0)         # degrees: a change of target smaller than this is ignored
    pulses: bool = True                                 # the target reaches the servo only on its 50 Hz pulses
    sensor_noise: tuple[float, float] = (0.0, 1.0)      # degrees, one standard deviation, on the lean read
    rate_noise: tuple[float, float] = (0.0, 5.0)        # degrees a second, on the lean speed read
    sensor_delay: tuple[float, float] = (0.0, 0.02)     # seconds the reading is late
    mass: tuple[float, float] = (0.85, 1.15)            # × each part's mass
    friction: tuple[float, float] = (0.4, 1.0)          # the foot on the table

    def draw(self, rng: random.Random) -> dict:
        """One stand-in's knobs, drawn from the ranges."""
        out = {}
        for f in fields(self):
            value = getattr(self, f.name)
            out[f.name] = value if isinstance(value, bool) else rng.uniform(*value)
        return out

    @classmethod
    def drawn_scale(cls, low: float = 0.0, high: float = 1.0) -> "DrawnScale":
        """Gaps whose size each episode draws too: a scale from low to high, then every knob from Gaps.scaled(scale).
        Trains for real gaps of any size up to the guesses, not only the guesses."""
        return DrawnScale(low, high)

    @classmethod
    def scaled(cls, scale: float) -> "Gaps":
        """Every range shrunk (or grown) about the stand-in as built: 0 closes every gap, 1 is Gaps()."""
        full, out = cls(), {}
        for f in fields(cls):
            value = getattr(full, f.name)
            if isinstance(value, bool):
                out[f.name] = value if scale > 0 else False
            else:
                built = EXACT[f.name]
                out[f.name] = tuple(built + (v - built) * scale for v in value)
        return cls(**out)


@dataclass(frozen=True)
class DrawnScale:
    """Gaps.drawn_scale(low, high): each episode draws the gaps' scale, then the knobs at that scale."""
    low: float = 0.0
    high: float = 1.0

    def draw(self, rng: random.Random) -> dict:
        return Gaps.scaled(rng.uniform(self.low, self.high)).draw(rng)


# the knobs with every gap closed: the simulated stand-in as built
EXACT = {"servo_speed": 1.0, "servo_torque": 1.0, "dead_band": 0.0, "pulses": False,
         "sensor_noise": 0.0, "rate_noise": 0.0, "sensor_delay": 0.0, "mass": 1.0, "friction": 0.8}


class ServoStand(Environment):
    name = "servo stand"
    max_steps = 180
    frame_skip = 8                          # 240 physics steps a second, 30 decisions a second
    physics_step = 1 / 240
    width, height = 640, 480
    scale = 1000                            # pixels a metre: one pixel is one millimetre
    reward_text = ("+1 for every step the stand-in stays up", (Value("reward a step", 1),))
    failure_text = ("the body leaned past 40°, or the foot rolled past 60° and off its sole",
                    (Value("lean", 40, "°"), Value("roll", 60, "°")))
    RANGE = 60.0                            # degrees: an action of 1 sets the servo 60° from straight
    PUSH_TIMES = (1.0, 3.0, 5.0)            # seconds
    PUSH = (30.0, 80.0)                   # mm/s: the change of the body's speed a push gives, drawn per push
    PULSE = 0.02                            # seconds between a servo's pulses: 50 Hz

    # the stand-in, in millimetres
    ROCKER = 100.0                          # mm: the foot's sole is an arc of this radius, centred on the ankle
    BODY = (30.0, 220.0, 20.0)              # width, height, depth
    TOP = 0.0                               # grams: an extra weight at the top (none as built)
    FLOOR = 400.0

    def __init__(self, gaps: Gaps | None = None, push: tuple[float, float] | None = None) -> None:
        """gaps: None for the stand-in exactly as simulated, or a Gaps to draw a different one each episode."""
        super().__init__()
        self.gaps = gaps
        if push is not None:
            self.PUSH = (float(push[0]), float(push[1]))
        self.action_space = Box(-1, 1, 1, names=("servo angle",))
        self.observation_space = Box(-5, 5, 3, names=("lean read", "lean speed read", "servo angle asked"))

    def make_world(self):
        return World(gravity=self.gravity, scale=self.scale, step_size=self.physics_step)

    # ---- the scene
    def build(self, world) -> None:
        # pushes first, from the scene's random, so a seed gives the same pushes with the gaps on or off
        self.pushes = [self.random.choice((-1, 1)) * self.random.uniform(*self.PUSH) for _ in self.PUSH_TIMES]
        if self.gaps is None:
            self.knobs = dict(EXACT)
            self._noise = None
        else:
            name = self._seed if self._seed is not None else self.random.getrandbits(64)
            knobs_random = random.Random(f"gaps {name}")
            self.knobs = self.gaps.draw(knobs_random)
            self._noise = random.Random(f"noise {name}")
            self._phase = knobs_random.uniform(0, self.PULSE)
        k = self.knobs
        bw, bh, bd = self.BODY
        self.foot_grams = sum(part[1] for part in FOOT_PARTS) * k["mass"]
        self.body_grams = BODY_PART[1] * k["mass"]
        self.sensor_grams = SENSOR_GRAMS * k["mass"]
        self.mount_grams = MOUNT_PART[1] * k["mass"]
        self.top_grams = self.TOP * k["mass"]
        x, floor = self.width / 2, self.FLOOR
        world.line(0, floor, self.width, floor, friction=k["friction"])
        r = self.ROCKER
        world.ignore("stand-in")                 # its parts pass through each other: only the foot meets the table
        # the rocker's sole is the shape that meets the table; its mass is in the parts, each at its own place
        self.foot = world.ball(x, floor - r, 2 * r, density=1e-3, friction=k["friction"], layer="stand-in")
        for _, grams, dx, dz in FOOT_PARTS:
            self.foot.add_box(dx, -dz, 6, 6, density=self._density(grams * k["mass"], 6, 6))
        ankle = floor - r
        up = BODY_PART[3]                                      # the body's centre, above the ankle
        self.body = world.box(x, ankle - up, bw, bh, density=self._density(self.body_grams, bw, bh),
                              layer="stand-in")
        # the lean sensor at the body block's centre, where the build mounts it (coordination, 17 Dec, with circuits'
        # CIR-30: the gyroscope reads the same anywhere on a stiff body, and nearer the ankle the accelerometer feels
        # less of the swing)
        self.body.add_box(0, 0, 10, 10, density=self._density(self.sensor_grams, 10, 10))
        self.body.add_box(MOUNT_PART[2], up - MOUNT_PART[3], 6, 6, density=self._density(self.mount_grams, 6, 6))
        if self.top_grams:
            self.body.add_box(0, -bh / 2 + 5, 10, 10, density=self._density(self.top_grams, 10, 10))
        spec = SG90 if (k["servo_speed"], k["servo_torque"]) == (1.0, 1.0) else MotorSpec(
            SG90.name, SG90.stall_torque * k["servo_torque"], SG90.top_speed * k["servo_speed"], SG90.travel,
            SG90.volts, f"{SG90.source}; × {k['servo_torque']:.2f} torque and × {k['servo_speed']:.2f} speed, "
            "drawn from the gaps' ranges", "typical")
        self.servo = world.servo(self.body, self.foot, x, ankle, spec)
        self.asked = 0.0                                    # the angle the agent last asked for, degrees
        self._sent = 0.0                                    # the angle the servo was last sent, past the dead band
        self._readings: list[tuple[float, float]] = []      # the true lean and lean speed, one per physics step
        self._pushed = 0

    def _density(self, grams: float, w_mm: float, h_mm: float) -> float:
        """Box2D's 2D density (kg per m²) that gives a box of w × h mm this many grams."""
        return grams / 1000 / (w_mm / 1000 * h_mm / 1000)

    # ---- each physics step
    def _physics_step(self, action) -> None:
        w, k = self.world, self.knobs
        if self._pushed < len(self.PUSH_TIMES) and w.time >= self.PUSH_TIMES[self._pushed] - 1e-9:
            self.body.push(self.pushes[self._pushed], 0)
            self._pushed += 1
        self.asked = float(action[0]) * self.RANGE
        if not k["pulses"] or self._pulse_now():
            if abs(self.asked - self._sent) > k["dead_band"]:
                self._sent = self.asked
            self.servo.target = self._sent
        w.step()
        self._readings.append((self.body.angle, self.body.spin))

    def _pulse_now(self) -> bool:
        """Whether a 50 Hz pulse goes out in the physics step about to run."""
        h, t = self.world.step_size, self.world.time - self._phase
        return int((t + h) // self.PULSE) != int(t // self.PULSE) or t < 0 <= t + h

    def act(self, action) -> None:                      # every physics step goes through _physics_step
        pass

    # ---- what the agent sees
    def observe(self) -> list[float]:
        lean, rate = self._read()
        return [lean / 30, rate / 200, self.asked / self.RANGE]

    def _read(self) -> tuple[float, float]:
        k = self.knobs
        if not self._readings:
            lean, rate = self.body.angle, self.body.spin
        else:
            back = int(k["sensor_delay"] / self.world.step_size + 0.5)
            lean, rate = self._readings[max(0, len(self._readings) - 1 - back)]
        if self._noise is not None:
            lean += _exact.gauss(self._noise, 0.0, k["sensor_noise"])
            rate += _exact.gauss(self._noise, 0.0, k["rate_noise"])
        return lean, rate

    def reward(self) -> float:
        return 1.0

    def done(self) -> bool:
        return abs(self.body.angle) > 40 or abs(self.foot.angle) > 60

    def info(self) -> dict:
        return {"knobs": dict(self.knobs)} if self.world is not None else {}

    # ---- what it rests on
    def lines(self) -> list[Assumption]:
        """The stand-in's numbers and where each comes from; all of it simulation, real hardware not tested."""
        return [
            Assumption("model", "simplified", f"{UNTESTED}: a 2D side view; the stand-in tilts forwards and back "
                       "only, and the gears' play is not modelled", (), self.name),
            Assumption("model", "typical", f"the masses are {SOLIDS}: printed at {FILL} of solid (walls and infill) "
                       f"in PLA at {PLA} g/cm³, the body {self.body_grams:.1f} g and the foot "
                       f"{self.foot_grams:.1f} g with its runners, deck, tower, bracket and SG90; each part is a small "
                       f"block at its centre of mass; the lean sensor adds {self.sensor_grams:.0f} g at the body block's centre, "
                       f"{BODY_PART[3]:g} mm above the ankle, on a {self.mount_grams:.1f} g mount (funground #68)" + (f", and {self.top_grams:.0f} g sits at the top"
                                                                  if self.top_grams else ""),
                       (Value("fill", FILL), Value("PLA density", PLA, "g/cm³"),
                        Value("body", self.body_grams, "g"), Value("foot", self.foot_grams, "g"),
                        Value("sensor", self.sensor_grams, "g"), Value("mount", self.mount_grams, "g"),
                        Value("top", self.top_grams, "g")), self.name),
            Assumption("model", "typical", f"an SG90 weighs {SG90_GRAMS:g} g and the lean sensor {SENSOR_GRAMS:g} g",
                       (Value("SG90", SG90_GRAMS, "g"), Value("sensor", SENSOR_GRAMS, "g")), self.name),
            Assumption("model", "simplified" if self.gaps is None else "typical",
                       "every gap closed: the servo exact and at once, the sensor exact and on time"
                       if self.gaps is None else "each gap drawn per episode from a range that is a guess, not a "
                       "measurement", (), self.name),
        ] + ([] if self.world is None else self.servo.lines())


ENVIRONMENTS["servo stand"] = ServoStand
