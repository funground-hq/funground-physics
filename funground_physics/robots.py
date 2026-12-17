"""Three robots to start from (FP-118, the portfolio's PHY-17): an arm, a car and a walker.

Each is built in a world you give it, out of the bodies, joints, servos and sensors the library already has, and
each keeps them **by name**, so you can look inside:

    robot.parts       {name: body}                    what it is made of
    robot.joints      {name: hinge, servo or wheel}   what moves it
    robot.sensors     {name: sensor}                  what it feels (the car's)
    robot.describe()  the three above as text, a line each

Each has **one task**, a small program that does it (`control()`, called before each step), and a **check** that
measures how well it did, against what was needed:

    robot         task                                          the check
    Arm  (2D)     put its tip on a point                        the tip within 1 cm of the point
    Car  (2D)     drive to a mark, counting wheel turns         its nose within 5 cm of the mark, the bumper unpressed
    Walker (3D)   walk forward                                  1 m in 10 s, and upright all the way

    from funground_physics import World
    from funground_physics.robots import Arm

    world = World(scale=1000)
    arm = Arm(world, 200, 300)
    arm.reach(300, 200)             # the point to put its tip on, pixels
    check = arm.run(2.0)            # steps the world by hand, its program before each step
    check.done, check.text          # True, "the tip is 0.5 cm from the point: within 1 cm"

In a sketch, call `robot.control()` before `world.update()` instead of `run()`; `robot.check()` says how it is
doing at any moment. `robot.lines()` says what the robot itself rests on, and `world.assumptions()` adds the
servos' and sensors' own lines.

These are the library half of PHY-17. The other half, opening each one in Play (FunGround's editor) to change and
run, needs Play's code, which this repository does not have.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .honest import Assumption, Value, sig


@dataclass(frozen=True)
class Check:
    """How well a robot did its task: what was measured, what was needed, and whether that is enough."""
    task: str
    done: bool
    measured: Value
    needed: Value
    text: str
    more: tuple[Value, ...] = ()        # any other number the text gives

    def line(self) -> Assumption:
        """The check as an honest line: its numbers traced to its values."""
        return Assumption("model", "simplified", self.text, (self.measured, self.needed, *self.more), self.task)


class _Robot:
    kind = "robot"
    task = ""

    def __init__(self, world, name: str | None) -> None:
        self.world = world
        self.name = name or self.kind
        self.parts: dict = {}
        self.joints: dict = {}
        self.sensors: dict = {}

    def control(self) -> None:
        """One go of the robot's own program: read what it needs, set its motors. Call it before each step."""

    def check(self) -> Check:
        raise NotImplementedError

    def lines(self) -> list[Assumption]:
        return []

    def run(self, seconds: float) -> Check:
        """Step the world by hand for `seconds`, the robot's program before each step; then check the task."""
        for _ in range(round(seconds / self.world.step_size)):
            self.control()
            self.world.step()
        return self.check()

    def describe(self) -> str:
        """What it is made of, what moves it and what it feels, a line each, then its task."""
        def names(d):
            return ", ".join(d) if d else "none"
        return (f"{self.name} ({self.kind})\n  parts: {names(self.parts)}\n  joints: {names(self.joints)}\n"
                f"  sensors: {names(self.sensors)}\n  task: {self.task}")

    def _check(self, done: bool, measured: Value, needed: Value, text: str, *more: Value) -> Check:
        return Check(f"{self.name}: {self.task}", done, measured, needed, text, more)


# ---- the arm (2D) -----------------------------------------------------------------------------------------------
class Arm(_Robot):
    """Two links on a fixed base, each turned by a servo (an SG90 unless `spec` says otherwise), in a 2D world.

    It starts straight out to the right. `reach(x, y)` works out the two servo angles that put its tip on the point,
    by plane geometry (two-link inverse kinematics: the triangle the two links make with the line to the point), and
    sends the servos there. It says False if the point is out of reach: too far, too near, or past a servo's travel.
    """
    kind = "arm"
    task = "put its tip on a point, within 1 cm"
    TOLERANCE = 1.0                 # cm

    def __init__(self, world, x: float, y: float, *, upper: float = 0.10, lower: float = 0.08,
                 masses: tuple[float, float] = (0.010, 0.008), spec=None, name: str | None = None) -> None:
        """x, y: the shoulder, pixels. upper, lower: the links' lengths, metres. masses: theirs, kg."""
        from .motors import SG90
        super().__init__(world, name)
        self.spec = spec or SG90
        self.x, self.y = float(x), float(y)
        self.lengths, self.masses = (upper, lower), masses
        s = world.scale
        a, b = upper * s, lower * s
        thick = 0.008 * s                                   # 8 mm thick links
        base = world.box(x - 0.02 * s, y, 0.03 * s, 0.04 * s, fixed=True)
        base.fill = "dimgray"
        top = world.box(x + a / 2, y, a, thick, density=masses[0] / (upper * 0.008))
        top.fill = "steelblue"
        end = world.box(x + a + b / 2, y, b, thick, density=masses[1] / (lower * 0.008))
        end.fill = "lightsteelblue"
        self.parts = {"base": base, "upper link": top, "lower link": end}
        self.joints = {"shoulder": world.servo(top, None, x, y, self.spec, name=f"{self.name} shoulder"),
                       "elbow": world.servo(end, top, x + a, y, self.spec, name=f"{self.name} elbow")}
        self.target: tuple[float, float] | None = None

    def angles_for(self, x: float, y: float) -> tuple[float, float] | None:
        """The shoulder and elbow angles (degrees, clockwise, the elbow's from the upper link) that put the tip on
        (x, y); None if no angles within the servos' travel can. Of the two ways to bend, elbow down if it can."""
        l1, l2 = self.lengths
        dx, dy = (x - self.x) / self.world.scale, (y - self.y) / self.world.scale
        far = math.hypot(dx, dy)
        if not abs(l1 - l2) <= far <= l1 + l2:
            return None
        bend = math.acos(max(-1.0, min(1.0, (far * far - l1 * l1 - l2 * l2) / (2 * l1 * l2))))
        low, high = self.spec.travel or (-math.inf, math.inf)
        for elbow in (bend, -bend):                         # elbow down first (clockwise), then elbow up
            shoulder = math.atan2(dy, dx) - math.atan2(l2 * math.sin(elbow), l1 + l2 * math.cos(elbow))
            angles = math.degrees(shoulder), math.degrees(elbow)
            if all(low <= a <= high for a in angles):
                return angles
        return None

    def reach(self, x: float, y: float) -> bool:
        """Aim the tip at (x, y), pixels: the servos turn there in the steps that follow. False: out of reach
        (the servos still go as near as their travel lets them)."""
        self.target = (float(x), float(y))
        angles = self.angles_for(x, y)
        if angles is None:
            dx, dy = x - self.x, y - self.y
            self.joints["shoulder"].target = math.degrees(math.atan2(dy, dx))
            self.joints["elbow"].target = 0.0
            return False
        self.joints["shoulder"].target, self.joints["elbow"].target = angles
        return True

    @property
    def tip(self) -> tuple[float, float]:
        """Where the tip is now, pixels: the far end of the lower link, as the world has it."""
        end = self.parts["lower link"]
        half = self.lengths[1] * self.world.scale / 2
        c, s = math.cos(math.radians(end.angle)), math.sin(math.radians(end.angle))
        return end.x + half * c, end.y + half * s

    def miss(self) -> float:
        """How far the tip is from the point, cm."""
        if self.target is None:
            raise ValueError("no point to reach yet: call reach(x, y) first")
        return math.dist(self.tip, self.target) / self.world.scale * 100

    def check(self) -> Check:
        cm = self.miss()
        done = cm <= self.TOLERANCE
        return self._check(done, Value("miss", cm, "cm"), Value("tolerance", self.TOLERANCE, "cm"),
                           f"the tip is {sig(cm, 2)} cm from the point: "
                           f"{'within' if done else 'more than'} {sig(self.TOLERANCE)} cm")

    def lines(self) -> list[Assumption]:
        (l1, l2), (m1, m2) = self.lengths, self.masses
        return [
            Assumption("model", "simplified", f"two stiff links, {sig(l1 * 100)} cm and {sig(l2 * 100)} cm long, "
                       f"{sig(m1 * 1000)} g and {sig(m2 * 1000)} g, each turned by its own {self.spec.name}",
                       (Value("upper link", l1 * 100, "cm"), Value("lower link", l2 * 100, "cm"),
                        Value("upper mass", m1 * 1000, "g"), Value("lower mass", m2 * 1000, "g")), self.name),
            Assumption("model", "simplified", "its program works out the servo angles by plane geometry from the "
                       "links' lengths, so it is only as right as those lengths, and it trusts the servos to get "
                       "there: a link that bends or sags is not in the sum", (), self.name),
        ]


# ---- the car (2D) -----------------------------------------------------------------------------------------------
class Car(_Robot):
    """A small robot car on a flat floor in a 2D world: a 25 cm chassis, two driven wheels, and #42's four sensors
    (FP-117): an HC-SR04 on its nose, a touch switch behind its bumper, a slotted wheel on its back wheel and an
    MPU-6050 on its chassis.

    `drive_to(cm)` puts a mark that far ahead of its nose. Its program counts the wheel's slots to know how far it
    has gone, slows as the count nears the mark, and brakes there; it also brakes if the HC-SR04 sees something
    nearer than STOP_CM. The check measures where the nose really is, which the car itself cannot see: a wheel that
    slips or sinks into the floor counts more than the car has gone.
    """
    kind = "car"
    task = "drive to a mark, within 5 cm, without bumping into anything"
    TOLERANCE = 5.0                  # cm
    STOP_CM = 25.0                   # brake if something is nearer than this ahead
    WHEEL_CM = 6.5                   # the wheels' diameter
    TOP = 600.0                      # °/s: the fastest it turns its wheels
    RAMP = 20.0                      # °/s more each step at most, setting off: faster and the wheels spin
    SLOW_CM = 30.0                   # starts slowing this far from the mark

    def __init__(self, world, x: float, floor: float, *, noise: bool = False, seed: int = 0,
                 name: str | None = None) -> None:
        """x: where its middle starts, pixels. floor: the floor's height there, pixels (y grows down)."""
        from .sensing import DistanceSensor, TiltSensor, TouchSensor, WheelSensor
        super().__init__(world, name)
        s = world.scale / 100                                    # pixels a centimetre
        r = self.WHEEL_CM / 2 * s
        axle = floor - r
        body = world.box(x, axle - 6 * s, 25 * s, 7 * s, density=2.0)
        body.fill = "steelblue"
        wheels = {}
        for name_, dx in (("back wheel", -8.5), ("front wheel", 8.5)):
            wheel = world.ball(x + dx * s, axle, 2 * r, friction=1.2)
            wheel.fill = "black"
            wheels[name_] = wheel
        bumper = world.box(x + 13.5 * s, axle - 6 * s, 2 * s, 6 * s, density=0.5)
        bumper.fill = "gold"
        self.parts = {"chassis": body, **wheels, "bumper": bumper}
        self.joints = {f"{n} motor": world.wheel(body, w, motor_speed=0.0, strength=2, suspension=8, damping=0.7)
                       for n, w in wheels.items()}
        self.joints["bumper weld"] = world.weld(bumper, body, x + 12.5 * s, axle - 6 * s)
        self.sensors = {
            "distance": DistanceSensor(body, 12.5 * s, 0, noise=noise, respond=noise, seed=seed + 1,
                                       ignore=[bumper], name=f"HC-SR04 on {self.name}"),
            "bumper": TouchSensor(bumper, ignore=[body, *wheels.values()], name=f"bumper switch on {self.name}"),
            "wheel": WheelSensor(wheels["back wheel"], body, noise=noise, seed=seed + 2,
                                 name=f"slot sensor on {self.name}'s back wheel"),
            "tilt": TiltSensor(body, noise=noise, seed=seed + 3, name=f"MPU-6050 on {self.name}"),
        }
        self.mark: float | None = None                           # cm ahead of where the nose started
        self._start = self.nose
        self._speed = 0.0
        self.bumped = False
        self.braked_for: str | None = None                       # "the mark" or "something ahead"

    @property
    def nose(self) -> float:
        """The front of the bumper, pixels along the floor."""
        b = self.parts["bumper"]
        return b.x + self.world.scale / 100

    def travelled(self) -> float:
        """How far the nose has really gone, cm: what the check measures, not what the car counts."""
        return (self.nose - self._start) / self.world.scale * 100

    def counted(self) -> float:
        """How far the car thinks it has gone, cm: its wheel's count × π × the wheel's diameter."""
        return self.sensors["wheel"].distance(self.WHEEL_CM)

    def drive_to(self, cm: float) -> None:
        """Put a mark `cm` ahead of where the nose started, and set off for it."""
        self.mark = float(cm)
        self.braked_for = None

    def control(self) -> None:
        if self.sensors["bumper"].read():
            self.bumped = True
        if self.mark is None:
            return
        left = self.mark - self.counted()
        ahead = self.sensors["distance"].read()
        if ahead is not None and ahead < self.STOP_CM:
            self.braked_for = "something ahead"
        elif left <= 0:
            self.braked_for = self.braked_for or "the mark"
        if self.braked_for or left <= 0:
            self._speed, strength = 0.0, 4.0                     # 0 °/s at full strength: a brake
        else:
            wanted = min(self.TOP, max(0.2 * self.TOP, self.TOP * left / self.SLOW_CM))
            self._speed, strength = min(self._speed + self.RAMP, wanted), 2.0
        for n in ("back wheel motor", "front wheel motor"):
            self.joints[n].motor_speed = self._speed
            self.joints[n].strength = strength

    def check(self) -> Check:
        if self.mark is None:
            raise ValueError("no mark yet: call drive_to(cm) first")
        off = abs(self.travelled() - self.mark)
        done = off <= self.TOLERANCE and not self.bumped
        text = (f"its nose stopped {sig(off, 2)} cm from the mark: {'within' if off <= self.TOLERANCE else 'more than'}"
                f" {sig(self.TOLERANCE)} cm")
        if self.braked_for == "something ahead":
            text += f"; it braked for something nearer than {sig(self.STOP_CM)} cm ahead"
        if self.bumped:
            text += "; its bumper was pressed on the way"
        return self._check(done, Value("off", off, "cm"), Value("tolerance", self.TOLERANCE, "cm"), text,
                           Value("stop", self.STOP_CM, "cm"))

    def lines(self) -> list[Assumption]:
        return [
            Assumption("model", "simplified", f"its program knows how far it has gone only by counting a wheel's "
                       f"slots × π × the wheel's {sig(self.WHEEL_CM)} cm: a wheel that slips or sinks into the floor "
                       "counts more than the car has gone, and the car cannot tell",
                       (Value("wheel", self.WHEEL_CM, "cm"),), self.name),
            Assumption("model", "simplified", f"it sets off gently, at most {sig(self.RAMP)} °/s more each step, so "
                       f"the wheels grip, and brakes if its HC-SR04 reads under {sig(self.STOP_CM)} cm",
                       (Value("ramp", self.RAMP, "°/s"), Value("stop", self.STOP_CM, "cm")), self.name),
        ]


# ---- the walker (3D) --------------------------------------------------------------------------------------------
class Walker(_Robot):
    """A four-legged robot in a 3D world (MuJoCo), trotting: a 40 cm body on four legs, each a thigh and a shin with
    a motor at the hip and the knee. Diagonal legs move together (front left with back right), half a beat apart
    from the other pair: a trot.

    Its program is a fixed rhythm, not a learned gait and not a balancing one: each hip swings back and forth on a
    sine wave, and each knee bends while its leg swings forward, so the foot clears the floor. It reads no sensor.
    The rhythm was chosen by a sweep (FP-ADR-0047): the nine near it (hips 12°, knees 25° to 35°,
    0.9 to 1.1 steps a second) all walked 0.95 m to 1.38 m in 10 s, upright.
    """
    kind = "walker"
    task = "walk forward 1 m in 10 s, staying upright"
    DISTANCE = 1.0                   # m
    SECONDS = 10.0
    UPRIGHT = 0.9                    # the body's up direction at least this far up (cos 26°): upright
    HZ, HIP, KNEE = 1.0, 12.0, 35.0  # steps a second, the hips' swing either way and the knees' bend, degrees
    STRENGTH = 2.0                   # N·m: the most each joint's motor has
    PHASE = {"front left": 0.0, "back right": 0.0, "front right": math.pi, "back left": math.pi}

    def __init__(self, world, at: tuple[float, float] = (0.0, 0.0), *, name: str | None = None) -> None:
        super().__init__(world, name)
        ox, oy = at
        z = 0.26
        torso = world.box((ox, oy, z), (0.4, 0.2, 0.06), density=0.5, color="steelblue")
        torso.name = f"{self.name} body"
        self.parts = {"body": torso}
        for leg, x, y in (("front left", 0.17, 0.12), ("front right", 0.17, -0.12),
                          ("back left", -0.17, 0.12), ("back right", -0.17, -0.12)):
            x, y = x + ox, y + oy
            thigh = world.capsule((x, y, z), (x, y, z - 0.11), 0.04, density=0.4, color="goldenrod")
            shin = world.capsule((x, y, z - 0.11), (x, y, z - 0.22), 0.035, density=0.4, friction=1.2,
                                 color="goldenrod")
            self.parts[f"{leg} thigh"], self.parts[f"{leg} shin"] = thigh, shin
            self.joints[f"{leg} hip"] = world.hinge(thigh, torso, (x, y, z), (0, 1, 0), motor="angle",
                                                   strength=self.STRENGTH, limits=(-60, 60))
            self.joints[f"{leg} knee"] = world.hinge(shin, thigh, (x, y, z - 0.11), (0, 1, 0), motor="angle",
                                                    strength=self.STRENGTH, limits=(-5, 120))
        self._start = (ox, oy)
        self.lowest_up = 1.0

    def control(self) -> None:
        t = self.world.time
        for leg, phase in self.PHASE.items():
            p = 2 * math.pi * self.HZ * t + phase
            self.joints[f"{leg} hip"].target = -self.HIP * math.sin(p)     # minus: the swing that walks along +x
            self.joints[f"{leg} knee"].target = self.KNEE * max(0.0, math.cos(p))
        self.lowest_up = min(self.lowest_up, self.parts["body"].up[2])

    @property
    def mass(self) -> float:
        return sum(body.mass for body in self.parts.values())

    def walked(self) -> float:
        """How far the body has gone forward (along x), metres."""
        return self.parts["body"].x - self._start[0]

    def run(self, seconds: float | None = None) -> Check:
        return super().run(self.SECONDS if seconds is None else seconds)

    def check(self) -> Check:
        m = self.walked()
        upright = self.lowest_up >= self.UPRIGHT
        done = m >= self.DISTANCE and upright and self.world.time <= self.SECONDS + 1e-9
        text = (f"it walked {sig(m, 2)} m in {sig(self.world.time, 2)} s: "
                f"{'at least' if m >= self.DISTANCE else 'short of'} the {sig(self.DISTANCE)} m needed")
        if not upright:
            text += ", but it tipped over"
        return self._check(done, Value("walked", m, "m"), Value("needed", self.DISTANCE, "m"), text,
                           Value("time", self.world.time, "s"))

    def lines(self) -> list[Assumption]:
        return [
            Assumption("model", "simplified", f"a four-legged stand-in of {sig(self.mass)} kg, built in code: "
                       "boxes and capsules with made-up densities, not a real robot's parts",
                       (Value("mass", self.mass, "kg"),), self.name),
            Assumption("model", "simplified", f"its program is a fixed rhythm, {sig(self.HZ)} step a second, hips "
                       f"swinging {sig(self.HIP)}° either way, knees bending up to {sig(self.KNEE)}°: it reads no "
                       "sensor, so it does not catch itself if it stumbles",
                       (Value("rhythm", self.HZ, "Hz"), Value("hip swing", self.HIP, "°"),
                        Value("knee bend", self.KNEE, "°")), self.name),
            Assumption("model", "simplified", f"each joint's motor drives to its angle with at most "
                       f"{sig(self.STRENGTH)} N·m, at any speed: an ideal motor, not a datasheet's servo",
                       (Value("strength", self.STRENGTH, "N·m"),), self.name),
        ]
