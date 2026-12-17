"""Your own environment, without subclassing (FP-109, the portfolio's SIM-9).

Say four things about a world you build, and it becomes an environment the learners, the player and core's Clock
all take:

    from funground_physics.honest import Value
    from funground_physics.learn import Ends, Score, YourEnvironment

    def scene(world, random):                       # a fresh world each episode; random is seeded per episode
        cup = world.box(300, 330, 80, 10, scripted=True)
        ball = world.ball(300 + random.uniform(-60, 60), 80, 20)
        return {"cup": cup, "ball": ball}           # names for the parts below

    env = YourEnvironment(
        "cup", scene,
        sees={"ball from the cup": lambda it: (it.ball.x - it.cup.x) / 100,     # what the agent sees: numbers
              "cup speed": lambda it: it.cup.velocity[0] / 300},
        does={"move the cup": lambda it, a: setattr(it.cup, "velocity", (a * 300, 0))},  # what it can do, -1 to 1
        score=Score("+1 for every step the ball is in the cup", lambda it: ..., Value("reward a step", 1)),
        ends=Ends("the ball fell below the cup", lambda it: it.ball.y > it.cup.y + 20, ...),
        max_steps=300)

    sees     name -> function of the scene's parts, giving a number; the agent sees them in this order. A
             function may come as (function, low, high) when its numbers are not roughly -5 to 5.
    does     name -> function of the parts and one number from -1 to 1 (a motor speed, a push...). Continuous only.
    score    the reward, in a sentence: every number in the sentence must be one of its Values, or it is refused
             (the honest model, ADR-P3: a learner learns what it is paid for, so say what that is).
    ends     optional: when an episode is over early, also in a sentence with its Values.

Nothing is checked lazily: building the environment builds the scene once (seed 0) and calls every function, so a
typo shows up here, with the part's name, not three minutes into training.
"""
from __future__ import annotations

from types import SimpleNamespace
from typing import Callable

from ..honest import Explanation, Value, traceable
from ._env import Environment
from ._spaces import Box


class _Said:
    """A function with a sentence that says what it means, and the numbers in the sentence."""

    what = "it"

    def __init__(self, text: str, function: Callable, *values: Value) -> None:
        if not text or not callable(function):
            raise TypeError(f"{type(self).__name__}(text, function, *values): say {self.what} in words, then give "
                            "the function that computes it")
        missing = traceable(Explanation("result", text, tuple(values)))
        if missing:
            raise ValueError(f"{type(self).__name__}: {text!r} quotes {', '.join(missing)} but no Value gives "
                             f"{'it' if len(missing) == 1 else 'them'}: add Value(name, number) for each number "
                             "in the sentence")
        self.text, self.function, self.values = text, function, tuple(values)


class Score(_Said):
    """The reward: Score("+1 for every step the ball is in the cup", function, Value("reward a step", 1))."""
    what = "how it is scored"


class Ends(_Said):
    """When an episode is over early: Ends("the ball fell below the cup", function, ...)."""
    what = "when it ends"


def _named(error: Exception, message: str) -> Exception:
    """The same kind of error, with the part's name in front; the original if that kind cannot be made so."""
    try:
        return type(error)(message)
    except Exception:
        return error


def _parts(built) -> SimpleNamespace:
    if isinstance(built, dict):
        return SimpleNamespace(**built)
    if built is None:
        raise TypeError("the scene function must return its parts, for example {'cup': cup, 'ball': ball}")
    return built


class YourEnvironment(Environment):
    """An environment from a scene function and four parts (see the module's docstring). Use it as it is: every
    learner, `play()`, `as_gymnasium()` and `join(clock, policy)` take it."""

    def __init__(self, name: str, scene: Callable, *, sees: dict, does: dict, score: Score, ends: Ends | None = None,
                 max_steps: int = 500, gravity: float | tuple[float, float] = 9.8, scale: float = 50,
                 width: int = 600, height: int = 400, frame_skip: int = 2) -> None:
        super().__init__()
        if not sees or not does:
            raise ValueError("an environment needs at least one thing the agent sees and one it can do")
        if not isinstance(score, Score):
            raise TypeError("score= takes a Score(text, function, *values): say how it is scored")
        if ends is not None and not isinstance(ends, Ends):
            raise TypeError("ends= takes an Ends(text, function, *values), or nothing")
        self.name, self.scene = name, scene
        self.max_steps, self.gravity, self.scale = max_steps, gravity, scale
        self.width, self.height, self.frame_skip = width, height, frame_skip
        self._sees = {k: (v if isinstance(v, tuple) else (v, -5.0, 5.0)) for k, v in sees.items()}
        self._does = dict(does)
        self._score, self._ends = score, ends
        self.observation_space = Box([lo for _, lo, _ in self._sees.values()],
                                     [hi for _, _, hi in self._sees.values()], len(self._sees),
                                     names=tuple(self._sees))
        self.action_space = Box(-1, 1, len(self._does), names=tuple(self._does))
        self.reward_text = (score.text, score.values)
        self.failure_text = (ends.text, ends.values) if ends else None
        self._check()

    # ---- the four parts, called by Environment
    def build(self, world) -> None:
        self.parts = _parts(self.scene(world, self.random))

    def act(self, action) -> None:
        for apply, value in zip(self._does.values(), action):
            apply(self.parts, value)

    def observe(self) -> list[float]:
        return [float(f(self.parts)) for f, _, _ in self._sees.values()]

    def reward(self) -> float:
        return float(self._score.function(self.parts))

    def done(self) -> bool:
        return bool(self._ends.function(self.parts)) if self._ends else False

    def failure_says(self):
        return self.failure_text if self._ends else (None, ())

    def _check(self) -> None:
        """Build the scene once and call every part, naming the part that fails."""
        self.random.seed(0)
        self.world = self.make_world()
        try:
            built = self.scene(self.world, self.random)
        except Exception as error:
            self.world.close()
            raise _named(error, f"building the scene failed: {error}") from error
        try:
            self.parts = _parts(built)
            self._call_every_part()
        finally:
            self.world.close()
            self.world, self._seed = None, None

    def _call_every_part(self) -> None:
        for kind, items in (("sees", {k: f for k, (f, _, _) in self._sees.items()}),
                            ("does", {k: (lambda it, f=f: f(it, 0.0)) for k, f in self._does.items()}),
                            ("score", {"score": self._score.function}),
                            ("ends", {"ends": self._ends.function} if self._ends else {})):
            for part, function in items.items():
                try:
                    result = function(self.parts)
                except Exception as error:
                    raise _named(error, f"{kind} {part!r} failed on the first step: {error}") from error
                if kind in ("sees", "score") and not isinstance(result, (int, float)):
                    raise TypeError(f"{kind} {part!r} gave {result!r}; it must give a number")
