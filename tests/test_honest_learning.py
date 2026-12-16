"""FP-86 (the portfolio's SIM-10): every training run says its reward, its tries, its seed, the seeds its episodes
used, and when it fails, as honest-model lines (core's ADR-P3 shape)."""
import pytest

from funground_physics.honest import Assumption, Explanation, traceable
from funground_physics.learn import (Balance, Box, Environment, Reacher, cross_entropy, hill_climb, q_learning,
                                     random_search)


def small(learner, env, **kw):
    runs = {"cross_entropy": dict(generations=2, population=6, elite=2, episodes=1),
            "random_search": dict(tries=4, episodes=1), "hill_climb": dict(rounds=3, episodes=1),
            "q_learning": dict(episodes=5)}
    return learner(env, **{**runs[learner.__name__], **kw})


@pytest.mark.parametrize("learner", [cross_entropy, random_search, hill_climb, q_learning])
def test_every_learner_says_reward_tries_seed_episodes_and_failure(learner):
    run = small(learner, Balance()).training
    lines = run.lines()
    texts = [line.text for line in lines]
    assert texts[0].startswith("the reward: +1 for every step the pole stays up")
    assert texts[1].startswith(f"{learner.__name__} tried ")
    assert texts[2] == "its seed was 0: the same seed gives the same run"
    assert texts[3].startswith("its episodes used ")
    assert "failed (the pole leaned past 30° or the cart ran off its track)" in texts[4]
    assert isinstance(lines[0], Assumption) and lines[0].label == "simplified"
    assert all(isinstance(line, Explanation) and line.kind == "result" for line in (lines[1], lines[2], lines[4]))
    assert all(traceable(line) == [] for line in lines) and all(line.subject == "balance" for line in lines)


def test_the_tally_counts_every_episode_and_step():
    env = Balance()
    policy = cross_entropy(env, generations=2, population=5, elite=2, episodes=2)
    t = policy.training.tally
    # 2 generations of 5, 2 episodes each; the best so far again on generation 2's seeds; then the best and the
    # final mean, 10 episodes each, to choose between them (FP-96)
    assert t.episodes == 2 * 5 * 2 + 2 + 2 * 10 == t.failed + t.timed_out
    assert t.seeds == {1000, 1001, 1007, 1008} | set(range(1500, 1510))     # 1000 + 7 × generation, + 1; the check
    assert t.steps >= t.episodes and t.shortest_failure >= 1
    assert f"tried 42 episodes of at most 500 steps: {t.steps} steps in all" in str(policy.training)


def test_the_same_seed_says_the_same_run():
    a, b = small(random_search, Balance(), seed=3), small(random_search, Balance(), seed=3)
    assert str(a.training) == str(b.training) and a.weights == b.weights
    assert "its seed was 3" in str(a.training)


def test_an_environment_that_cannot_fail_says_so():
    lines = small(random_search, Reacher()).training.lines()
    assert lines[-1].text == "no episode can fail: each runs its 150 steps"


def test_the_lines_keep_the_settings_it_trained_with():
    env = Balance()
    env.max_steps = 50
    run = small(random_search, env).training
    env.max_steps = 500
    assert "of at most 50 steps" in run.lines()[1].text


class Hop(Environment):
    """A learner's own environment, which does not describe itself."""

    name = "hop"
    max_steps = 20

    def __init__(self):
        super().__init__()
        self.action_space = Box(-1, 1, 1)
        self.observation_space = Box(-5, 5, 1)

    def build(self, world):
        self.ball = world.ball(100, 100, 20)

    def act(self, action):
        self.ball.thrust(0, -action[0] * 50)

    def observe(self):
        return [self.ball.y / 100]

    def reward(self):
        return 1.0

    def done(self):
        return self.ball.y > 300


def test_an_environment_that_does_not_describe_itself_says_so():
    texts = [line.text for line in small(random_search, Hop()).training.lines()]
    assert texts[0].startswith("the reward: whatever its reward() gives: this environment does not say")
    assert "its done() said so: this environment does not say why" in texts[-1]


def test_an_episode_with_no_seed_is_said():
    from funground_physics.learn._honest_learn import Tally, TrainingRun
    env, tally = Balance(), Tally()
    tally.started(None)
    tally.started(4)
    text = str(TrainingRun(env, "by hand", None, tally, 500, 1 / 30))
    assert "it had no seed, so this run cannot be repeated exactly" in text
    assert "and 1 episode had none" in text


def test_episodes_outside_a_learner_are_not_tallied():
    env = Balance()
    env.reset(seed=1)
    env.step(1)
    assert env._tally is None
