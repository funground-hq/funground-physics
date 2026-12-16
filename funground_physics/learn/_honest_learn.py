"""Honest lines for learning (FP-86, the portfolio's SIM-10; core's ADR-P3 shape, as in `funground_physics.honest`).

Every training run says, as lines a learner can read:

    the reward          what it is paid for: a stand-in for what we want, so `simplified`
    the tries           how many episodes and steps it learned from
    the seed            which seed it started from, and that the same seed gives the same run
    the episodes        which seeds its episodes used: a policy is only tested on those
    when it fails       how many episodes ended early, why, and the shortest; or that none can fail

    policy = cross_entropy(env, generations=10)
    print(*policy.training.lines(), sep="\\n")

The environment keeps the tally (`Tally`) while a learner runs; the learner hands it to `TrainingRun`.
"""
from __future__ import annotations

import functools
import inspect
from dataclasses import dataclass, field

from ..honest import Assumption, Explanation, Value, sig


@dataclass
class Tally:
    """What happened in the episodes of one training run."""

    episodes: int = 0
    steps: int = 0
    failed: int = 0                 # ended early: the environment's done() said so (terminated)
    timed_out: int = 0              # ran to max_steps (truncated)
    shortest_failure: int | None = None
    seeds: set = field(default_factory=set)
    unseeded: int = 0               # episodes started with no seed: they cannot be repeated

    def started(self, seed: int | None) -> None:
        self.episodes += 1
        if seed is None:
            self.unseeded += 1
        else:
            self.seeds.add(seed)

    def stepped(self) -> None:
        self.steps += 1

    def ended(self, terminated: bool, steps: int) -> None:
        if terminated:
            self.failed += 1
            self.shortest_failure = steps if self.shortest_failure is None else min(self.shortest_failure, steps)
        else:
            self.timed_out += 1


def _n(count: int, one: str, many: str | None = None) -> str:
    return f"{count} {one if count == 1 else (many or one + 's')}"


@dataclass
class TrainingRun:
    """One learner's run on one environment, said as honest-model lines."""

    env: object
    learner: str
    seed: int | None
    tally: Tally
    max_steps: int = 0              # as it was while training: an environment can change after
    step_seconds: float = 0.0       # simulated seconds in one agent step

    def lines(self) -> list:
        env, t, who = self.env, self.tally, self.env.name
        lines: list = []
        reward_says, reward_values = env.reward_says()
        lines.append(Assumption("model", "simplified", f"the reward: {reward_says}; it stands in for what we want, "
                                "and the agent learns only what it pays for", list(reward_values), who))
        seconds = t.steps * self.step_seconds
        lines.append(Explanation("result", f"{self.learner} tried {_n(t.episodes, 'episode')} of at most "
                                 f"{self.max_steps} steps: {_n(t.steps, 'step')} in all, {sig(seconds)} simulated "
                                 "seconds", [Value("episodes", t.episodes), Value("most steps", self.max_steps),
                                             Value("steps", t.steps), Value("simulated time", sig(seconds), "s",
                                                                            si=seconds)], who))
        if self.seed is None:
            lines.append(Explanation("result", "it had no seed, so this run cannot be repeated exactly", (), who))
        else:
            lines.append(Explanation("result", f"its seed was {self.seed}: the same seed gives the same run",
                                     [Value("seed", self.seed)], who))
        if t.seeds:
            low, high = min(t.seeds), max(t.seeds)
            span = f"{low}" if low == high else f"from {low} to {high}"
            text = (f"its episodes used {_n(len(t.seeds), 'seed')}, {span}: what it learned is tested only on "
                    "those starts")
            values = [Value("seeds", len(t.seeds)), Value("lowest seed", low), Value("highest seed", high)]
            if t.unseeded:
                text += f", and {_n(t.unseeded, 'episode')} had none"
                values.append(Value("unseeded episodes", t.unseeded))
            lines.append(Assumption("model", "simplified", text, values, who))
        fails_says, fail_values = env.failure_says()
        if fails_says is None:
            lines.append(Explanation("result", f"no episode can fail: each runs its {self.max_steps} steps",
                                     [Value("steps", self.max_steps)], who))
        elif t.failed:
            lines.append(Explanation("result", f"{t.failed} of {_n(t.episodes, 'episode')} failed ({fails_says}); "
                                     f"the shortest lasted {_n(t.shortest_failure, 'step')}, and {t.timed_out} ran "
                                     f"all {self.max_steps}",
                                     [Value("failed", t.failed), Value("episodes", t.episodes),
                                      Value("shortest", t.shortest_failure), Value("ran all", t.timed_out),
                                      Value("most steps", self.max_steps), *fail_values], who))
        else:
            lines.append(Explanation("result", f"none of {_n(t.episodes, 'episode')} failed ({fails_says}): each ran "
                                     f"all {self.max_steps} steps", [Value("episodes", t.episodes),
                                                                   Value("most steps", self.max_steps),
                                                                   *fail_values], who))
        return lines

    def __str__(self) -> str:
        return "\n".join(str(line) for line in self.lines())


def tracked(name: str):
    """For a learner `f(env, ..., seed=...)`: tally its episodes, and give what it returns `.training`."""

    def wrap(learner):
        signature = inspect.signature(learner)

        @functools.wraps(learner)
        def run(env, *args, **kwargs):
            bound = signature.bind(env, *args, **kwargs)
            bound.apply_defaults()
            tally, outer = Tally(), getattr(env, "_tally", None)
            env._tally = tally
            try:
                result = learner(*bound.args, **bound.kwargs)
            finally:
                env._tally = outer
            result.training = TrainingRun(env, name, bound.arguments.get("seed"), tally, env.max_steps,
                                          env.frame_skip * env.step_size)
            return result

        return run

    return wrap
