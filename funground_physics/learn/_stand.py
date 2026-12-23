"""Learn to stand: the stand-in figure keeps its balance when pushed (FP-94, the portfolio's SIM-27).

The figure from FP-92 with a servo at every joint (FP-93) stands on the ground. Three times in an episode it is
pushed, each time from a direction its seed chooses. The agent sees how the torso leans and how fast, and moves the
ankles and hips: the same four offsets on both legs.

    observation  torso lean forward and sideways (in 30°s), how fast each changes (in 100°/s), torso speed
                 forward and sideways (in m/s), and the four offsets it set last (so it knows where its legs are)
    action       four numbers from -1 to 1: ankle pitch, ankle roll, hip pitch, hip roll; each × 20° from straight;
                 with knees=True a fifth, the crouch: 0° to 30° (FP-95)
    reward       +1 for every step it stays up; an episode ends when the torso leans past 45° or sinks below 20 cm
    episode      10 s at most (300 agent steps); pushes at 2, 5 and 8 s, each for 0.1 s

Needs the 3D extra (MuJoCo).
"""
from __future__ import annotations

import math

from ..honest import Value
from ._env import Environment
from ._envs import ENVIRONMENTS
from ._spaces import Box

SIDES = ("left", "right")


class Stand(Environment):
    name = "stand"
    max_steps = 300
    width, height = 640, 480
    reward_text = ("+1 for every step the figure stays up", (Value("reward a step", 1),))
    failure_text = ("the torso leaned past 45° or sank below 20 cm", (Value("lean", 45, "°"), Value("height", 20, "cm")))
    RANGE = 20.0                         # degrees: an action of 1 sets a joint 20° from straight
    PUSH_TIMES = (2.0, 5.0, 8.0)         # seconds
    PUSH_SECONDS = 0.1

    CROUCH = 15.0                        # degrees: with knees=True, a crouch action a bends 15° × (a + 1)

    LEAN_COST, RATE_COST = 0.5, 0.5     # shaped: the most a step's reward loses for lean, and for lean speed
    LEAN_SCALE, RATE_SCALE = 45.0, 200.0  # shaped: degrees, and degrees a second, at which each costs its most

    def __init__(self, push: float = 15.0, spec=None, knees: bool = False, shaped: bool = False,
                 heel: float | None = None, push_seconds: float | None = None) -> None:
        """push: the torso's acceleration during a push, m/s², for 0.1 s: a change of speed of push / 10 m/s.
        push_seconds: how long each push lasts, 0.1 s unless given: a longer, gentler one is a shove (FP-101).
        knees: a fifth action, the crouch: hips and ankles bend d°, knees 2d°, so the torso stays upright (FP-95).
        shaped: each step's reward also loses up to 0.5 for lean (all of it at 45°) and up to 0.5 for lean speed
        (all of it at 200°/s), so the learner is told how close it came, not only when it fell (FP-95).
        heel: the stand-in's heel in metres (4 cm as built): a stated change to the figure, not the learner (FP-95)."""
        super().__init__()
        self.push = float(push)
        self._spec = spec
        self.knees = bool(knees)
        self.shaped = bool(shaped)
        self.heel = heel
        if push_seconds is not None:
            if not push_seconds > 0:
                raise ValueError(f"a push lasts more than 0 s (push_seconds is {push_seconds!r})")
            self.PUSH_SECONDS = float(push_seconds)
        if shaped:
            self.reward_text = (
                "+1 for every step the figure stays up, less up to 0.5 for its lean (all of it at 45°) and up to "
                "0.5 for how fast it leans (all of it at 200°/s): shaped, so it pays for staying still, not only "
                "for staying up",
                (Value("reward a step", 1), Value("lean cost", self.LEAN_COST), Value("lean", self.LEAN_SCALE, "°"),
                 Value("lean speed cost", self.RATE_COST), Value("lean speed", self.RATE_SCALE, "°/s")))
        names = ("ankle pitch", "ankle roll", "hip pitch", "hip roll") + (("crouch",) if knees else ())
        self.action_space = Box(-1, 1, len(names), names=names)
        self.observation_space = Box(-5, 5, 6 + len(names), names=(
            "lean forward", "lean sideways", "leaning forward speed", "leaning sideways speed", "speed forward",
            "speed sideways", *(f"{n} set" for n in names)))

    def make_world(self):
        from ..three import World as World3D
        return World3D(gravity=9.8)

    def build(self, world) -> None:
        from ..figure import Figure, stand_in
        from ..motors import MG996R
        world.ground(size=4, tiles=16)
        world.view.target, world.view.distance, world.view.above, world.view.around = (0, 0, 0.15), 1.2, 15, 35
        rig = stand_in() if self.heel is None else stand_in(heel=self.heel)
        self.figure = Figure(world, rig, servos=self._spec or MG996R)
        self.torso = self.figure.root
        self.pushes = [self.random.uniform(0, 2 * math.pi) for _ in self.PUSH_TIMES]
        self._set = [0.0] * self.action_space.shape[0]
        self._last = (0.0, 0.0)

    # ---- how the torso leans: from its up direction
    def lean(self) -> tuple[float, float]:
        """Degrees the torso leans forward (towards +x) and sideways (towards +y)."""
        ux, uy, uz = self.torso.up
        return math.degrees(math.atan2(ux, uz)), math.degrees(math.atan2(uy, uz))

    def _pushing(self):
        t = self.world.time
        for at, angle in zip(self.PUSH_TIMES, self.pushes):
            if at <= t < at + self.PUSH_SECONDS:
                return angle
        return None

    def act(self, action) -> None:
        if self.world.steps % self.frame_skip == 0:            # once an agent step, not every physics step
            self._set = [float(a) for a in action]
            ankle_pitch, ankle_roll, hip_pitch, hip_roll = (a * self.RANGE for a in self._set[:4])
            crouch = self.CROUCH * (self._set[4] + 1) if self.knees else 0.0
            pose = {}
            for side in SIDES:
                pose |= {f"ankle pitch {side}": ankle_pitch - crouch, f"ankle roll {side}": ankle_roll,
                         f"hip pitch {side}": hip_pitch - crouch, f"hip roll {side}": hip_roll}
                if self.knees:
                    pose[f"knee {side}"] = 2 * crouch
            self.figure.pose(pose)
        angle = self._pushing()
        if angle is not None and self.push:
            self.torso.thrust((self.push * math.cos(angle), self.push * math.sin(angle), 0.0))

    def observe(self) -> list[float]:
        forward, sideways = self.lean()
        dt = self.frame_skip * self.world.step_size
        rate = ((forward - self._last[0]) / dt, (sideways - self._last[1]) / dt)
        self._last = (forward, sideways)
        vx, vy, _ = self.torso.velocity
        return [forward / 30, sideways / 30, rate[0] / 100, rate[1] / 100, vx, vy, *self._set]

    def reward(self) -> float:
        if not self.shaped:
            return 1.0
        forward, sideways = self.lean()
        dt = self.frame_skip * self.world.step_size
        rate = math.hypot(forward - self._last[0], sideways - self._last[1]) / dt
        lean = math.hypot(forward, sideways)
        return (1.0 - self.LEAN_COST * min(1.0, lean / self.LEAN_SCALE)
                - self.RATE_COST * min(1.0, rate / self.RATE_SCALE))

    def done(self) -> bool:
        forward, sideways = self.lean()
        return math.hypot(forward, sideways) > 45 or self.torso.position[2] < 0.20

    def info(self) -> dict:
        forward, sideways = self.lean()
        return {"lean": math.hypot(forward, sideways), "pushed": self._pushing() is not None}


ENVIRONMENTS["stand"] = Stand
