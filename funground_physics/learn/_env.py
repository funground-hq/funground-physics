"""The environment: a physics world that an agent acts in, step by step, for reward.

It has the shape of a Gymnasium environment (`reset(seed)` gives (observation, info); `step(action)` gives
(observation, reward, terminated, truncated, info)), so anything written for Gymnasium can drive it, and
`as_gymnasium()` wraps it as one. It does not need Gymnasium, numpy or any learning library: the physics knows
nothing about rewards, and the learning knows nothing about Box2D.

    world  ◄── build()      the scene, made afresh on every reset (so a seed gives exactly the same episode)
      │    ◄── act(action)   the agent's choice becomes motor speeds, thrusts, pushes
      │        world.step()  `frame_skip` fixed steps
      └──►    observe()     what the agent sees: a list of numbers
              reward()      how well it is doing this step
              done()        whether the episode is over (fell, crashed, reached)

A subclass fills in build, act, observe, reward and done (and may draw extra things in `draw_extras`).
"""
from __future__ import annotations

import random
from typing import Any

from .._world2d import World
from ..honest import Value
from ._spaces import Box, Discrete


class Environment:
    """Base class for a learning environment on a 2D world. Subclass it; see the module's docstring."""

    name = "environment"
    observation_space: Box
    action_space: Box | Discrete
    max_steps = 1000            # an episode is cut short ("truncated") after this many agent steps
    frame_skip = 2              # physics steps per agent step: the agent decides 30 times a second
    physics_step = 1 / 60       # seconds in one physics step; a clock it joins must step the same
    width, height = 600, 400    # the canvas it is drawn on, in pixels
    gravity: float | tuple[float, float] = 9.8
    scale = 50
    # What a training run says about this environment (FP-86): a sentence each, with every number in it as a Value.
    # A subclass sets them; without them the lines say that the environment does not describe itself.
    reward_text: tuple[str, tuple] | None = None      # e.g. ("+1 for every step the pole stays up", (Value(...),))
    failure_text: tuple[str, tuple] | None = None     # what done() means, e.g. ("the pole leaned past 30°", ...)

    def __init__(self) -> None:
        self.world: World | None = None
        self.random = random.Random()
        self.steps = 0
        self.total_reward = 0.0
        self.last_action: Any = None
        self.last_reward = 0.0
        self._seed: int | None = None
        self._tally = None              # a training run's Tally while a learner runs (FP-86)
        self._scene_clock = None        # core's Clock, once joined (FP-87)

    # ---- to fill in
    def make_world(self):
        """A fresh world for each episode: 2D by default; a 3D environment returns a three.World."""
        return World(gravity=self.gravity, scale=self.scale)

    def build(self, world) -> None:
        """Make the scene in a fresh world. Use self.random for anything random."""
        raise NotImplementedError

    def act(self, action) -> None:
        """Turn the agent's action into forces, motor speeds or pushes."""
        raise NotImplementedError

    def observe(self) -> list[float]:
        raise NotImplementedError

    def reward(self) -> float:
        raise NotImplementedError

    def done(self) -> bool:
        """True when the episode is over before max_steps (the agent fell, crashed or got there)."""
        return False

    def info(self) -> dict:
        return {}

    def draw_extras(self) -> None:
        """Draw anything that is not a body (a target, a score), after the world, with funground."""

    # ---- the Gymnasium-shaped interface
    def reset(self, seed: int | None = None, options: dict | None = None, _from_clock: bool = False
              ) -> tuple[list[float], dict]:
        clock = getattr(self, "_scene_clock", None)
        if clock is not None and not _from_clock:
            if clock.n != 0:
                self._refuse_on_clock("reset() on its own", "the scene's clock owns time; reset the clock, which "
                                      "resets every domain on it")
            return self._restart_on_clock()
        if seed is not None:
            self._seed = seed
            self.random.seed(seed)
        elif self._seed is None:
            self.random.seed()
        if self.world is not None:
            self.world.close()           # free the last episode's world now: Box2D allows 128 at once
        self.world = self.make_world()
        self.build(self.world)
        self.steps = 0
        self.total_reward = 0.0
        self.last_action, self.last_reward = None, 0.0
        if self._tally is not None:
            self._tally.started(seed)
        return self.observe(), self.info()

    def step(self, action) -> tuple[list[float], float, bool, bool, dict]:
        self._refuse_on_clock("step()", "the scene's clock steps it, and its policy chooses the actions")
        if self.world is None:
            raise RuntimeError("call reset() before step()")
        action = self._checked(action)
        for _ in range(self.frame_skip):
            self._physics_step(action)
        return self._agent_step_done(action)

    def _checked(self, action):
        if isinstance(self.action_space, Box):
            return self.action_space.clip(action if isinstance(action, (list, tuple)) else list(action))
        if not self.action_space.contains(int(action)):
            raise ValueError(f"action {action!r} is not one of 0 to {self.action_space.n - 1}")
        return int(action)

    def _physics_step(self, action) -> None:
        """One fixed physics step with the agent's action: the one path for step() and the scene's clock."""
        self.act(action)
        self.world.step()                 # thrust given by act() acts for this one step

    def _agent_step_done(self, action) -> tuple[list[float], float, bool, bool, dict]:
        self.steps += 1
        reward = float(self.reward())
        terminated = bool(self.done())
        truncated = not terminated and self.steps >= self.max_steps
        self.total_reward += reward
        self.last_action, self.last_reward = action, reward
        if self._tally is not None:
            self._tally.stepped()
            if terminated or truncated:
                self._tally.ended(terminated, self.steps)
        return self.observe(), reward, terminated, truncated, self.info()

    def close(self) -> None:
        self.world = None

    # ---- on core's simulation clock (FP-87, the portfolio's SIM-1; core's ADR-P2)
    #
    #   clock step ─▶ advance_to(t): one physics step with the current action
    #                 every frame_skip steps, an agent step: reward, done, a new observation, the next action
    #                 an episode that ended starts again at the next step, with the next seed
    #             ─▶ publish(): the agent step's observation, never a blend and never mid-step
    def join(self, clock, policy, seed: int | None = None) -> None:
        """Run this environment on the scene's clock: `policy` (observation -> action) chooses each action, and
        episodes follow one another with seeds seed, seed + 1, ... (none: unseeded)."""
        if getattr(self, "_scene_clock", None) is not None:
            raise RuntimeError("this environment is already on a scene's clock; it steps with one clock only")
        if not all(hasattr(clock, name) for name in ("add", "h", "t", "alpha")):
            raise TypeError(f"join() takes the scene's clock (add, h, t, alpha); {type(clock).__name__} is not one")
        self._policy, self._first_seed, self.episode = policy, seed, 0
        self.observation, _ = self.reset(seed=seed)
        if abs(clock.h - self.world.step_size) > 1e-12:
            raise ValueError(f"this environment's world steps {self.world.step_size:g} s and the clock {clock.h:g} s: "
                             "they must agree")
        self._ticks, self._sub, self._ended = 0, 0, False
        self.terminated = self.truncated = False
        self._action = self._checked(policy(self.observation))
        self._scene_clock = clock
        clock.add(self)

    def advance_to(self, t: float) -> None:
        """The scene's clock's call: one physics step for each of its steps up to t."""
        h = self._scene_clock.h
        while (self._ticks + 1) * h <= t + 1e-9:
            self._ticks += 1
            if self._ended:                                   # the last episode ended: the next one starts here
                self.episode += 1
                seed = None if self._first_seed is None else self._first_seed + self.episode
                self.observation, _ = self.reset(seed=seed, _from_clock=True)
                self.terminated = self.truncated = self._ended = False
                self._action = self._checked(self._policy(self.observation))
            self._physics_step(self._action)
            self._sub += 1
            if self._sub == self.frame_skip:
                self._sub = 0
                self.observation, _, self.terminated, self.truncated, _ = self._agent_step_done(self._action)
                self._ended = self.terminated or self.truncated
                if not self._ended:
                    self._action = self._checked(self._policy(self.observation))

    def publish(self) -> dict:
        """The latest agent step, as the agent saw it: observations never blend (ADR-P2)."""
        return {"episode": self.episode, "steps": self.steps, "observation": list(self.observation),
                "reward": self.last_reward, "total": self.total_reward,
                "done": bool(self.terminated or self.truncated)}

    def _refuse_on_clock(self, what: str, why: str) -> None:
        if getattr(self, "_scene_clock", None) is not None:
            raise RuntimeError(f"this environment is on the scene's clock, so it cannot {what}: {why}")

    def draw(self) -> None:
        """Draw the world and the extras with funground (for play() and recordings)."""
        if self.world is not None:
            self.world.draw()
            self.draw_extras()

    def _restart_on_clock(self) -> tuple[list[float], dict]:
        """The clock was reset (core's working default calls reset() on every domain): the first episode again."""
        clock, policy, seed = self._scene_clock, self._policy, self._first_seed
        self._scene_clock = None
        self._policy, self._first_seed, self.episode = policy, seed, 0
        self.observation, info = self.reset(seed=seed)
        self._ticks, self._sub, self._ended = 0, 0, False
        self.terminated = self.truncated = False
        self._action = self._checked(policy(self.observation))
        self._scene_clock = clock
        return self.observation, info

    def as_gymnasium(self):
        """This environment as a gymnasium.Env (needs gymnasium and numpy installed)."""
        from ._gym import wrap
        return wrap(self)

    # ---- what a training run says (FP-86)
    def reward_says(self) -> tuple[str, tuple]:
        """The reward in a sentence, with its numbers."""
        if self.reward_text is not None:
            return self.reward_text
        return "whatever its reward() gives: this environment does not say", ()

    def failure_says(self) -> tuple[str | None, tuple]:
        """What an episode ending early means, with its numbers; (None, ()) when no episode can end early."""
        if self.failure_text is not None:
            return self.failure_text
        if type(self).done is Environment.done:
            return None, ()
        return "its done() said so: this environment does not say why", ()

    @property
    def step_size(self) -> float:
        """Seconds in one physics step: the world's, else the environment's own (funground's default, 1/60)."""
        return self.world.step_size if self.world is not None else self.physics_step

    # ---- helpers for subclasses
    @property
    def seconds(self) -> float:
        """Simulated seconds since the episode began."""
        return self.world.time if self.world is not None else 0.0
