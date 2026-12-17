"""FP-109 (SIM-9): your own environment from a scene and four parts, no subclass (example 28)."""
import pytest

from funground_physics.honest import Value, traceable
from funground_physics.learn import Ends, Score, YourEnvironment, cross_entropy, evaluate


def scene(world, random):
    world.walls(600, 400, top=False)
    cup = world.box(300, 330, 90, 10, scripted=True)
    cup.add_box(-40, -20, 10, 40)
    cup.add_box(40, -20, 10, 40)
    ball = world.ball(300 + random.uniform(-200, 200), 60, 24, bounce=0.3)
    ball.velocity = (random.uniform(-150, 150), 0)
    return {"cup": cup, "ball": ball}


def in_the_cup(it):
    return abs(it.ball.x - it.cup.x) < 35 and it.cup.y - 45 < it.ball.y < it.cup.y


SEES = {"ball from the cup": lambda it: (it.ball.x - it.cup.x) / 100,
        "ball above the cup": lambda it: (it.cup.y - it.ball.y) / 100,
        "ball's sideways speed": lambda it: it.ball.velocity[0] / 300,
        "ball's falling speed": lambda it: it.ball.velocity[1] / 300,
        "cup's speed": lambda it: it.cup.velocity[0] / 300}
DOES = {"slide the cup": lambda it, a: setattr(it.cup, "velocity", (a * 300, 0))}
SCORE = Score("+1 for every step the ball is in the cup", lambda it: 1.0 if in_the_cup(it) else 0.0,
              Value("reward a step", 1))
ENDS = Ends("the ball reached the floor", lambda it: it.ball.y > 360)


def cup(**changes):
    parts = dict(sees=SEES, does=DOES, score=SCORE, ends=ENDS, max_steps=240)
    parts.update(changes)
    return YourEnvironment("cup", scene, **parts)


def test_its_spaces_carry_the_names_given():
    env = cup()
    assert env.observation_space.names == tuple(SEES) and env.action_space.names == ("slide the cup",)
    assert env.observation_space.size == 5 and env.action_space.low == [-1.0] and env.world is None


def test_the_same_seed_gives_the_same_episode():
    env = cup()
    runs = []
    for _ in range(2):
        obs, _ = env.reset(seed=4)
        trace = [obs]
        for i in range(60):
            trace.append(env.step([0.5 if i % 20 < 10 else -0.5]))
        runs.append(repr(trace))
    assert runs[0] == runs[1]


def test_cem_learns_to_keep_the_ball_in_the_cup_on_unseen_seeds():
    env = cup()
    still = evaluate(env, lambda seen: [0.0], episodes=20, seed=1)
    policy = cross_entropy(env, generations=10, population=20, elite=4, episodes=3)
    learned = evaluate(env, policy, episodes=20, seed=1)
    assert (still, round(learned, 1)) == (41.5, 211.9)          # of 240 steps; seeds 1-20, never trained on


def test_the_training_lines_say_the_reward_and_the_ending_traceably():
    env = cup()
    policy = cross_entropy(env, generations=1, population=4, elite=2, episodes=1)
    lines = policy.training.lines()
    assert "+1 for every step the ball is in the cup" in str(lines[0]) and lines[0].label == "simplified"
    assert any("the ball reached the floor" in str(line) for line in lines)
    assert all(traceable(line) == [] for line in lines)


def test_a_reward_whose_numbers_are_not_given_is_refused():
    with pytest.raises(ValueError, match="quotes 2"):
        Score("+2 for every step the ball is in the cup", lambda it: 2.0)
    with pytest.raises(ValueError, match="quotes 360"):
        Ends("the ball went below 360 px", lambda it: False)
    with pytest.raises(TypeError, match="say how it is scored"):
        cup(score=lambda it: 1.0)


def test_a_broken_part_is_named_when_the_environment_is_made():
    with pytest.raises(AttributeError, match="sees 'height'"):
        cup(sees={"height": lambda it: it.bal.y})
    with pytest.raises(TypeError, match="sees 'where' gave"):
        cup(sees={"where": lambda it: (it.ball.x, it.ball.y)})
    with pytest.raises(TypeError, match="must return its parts"):
        YourEnvironment("empty", lambda world, random: None, sees=SEES, does=DOES, score=SCORE)


def test_without_an_ending_no_episode_fails():
    env = cup(ends=None, max_steps=30)
    assert env.failure_says() == (None, ())
    env.reset(seed=1)
    for _ in range(29):
        assert env.step([0.0])[2:4] == (False, False)
    assert env.step([0.0])[3] is True


def test_it_runs_on_cores_clock_as_by_step():
    pytest.importorskip("funground._simulation")
    from funground._simulation import Clock
    policy = lambda seen: [max(-1.0, min(1.0, seen[0] * 3))]          # follow the ball
    env = cup(max_steps=90)
    clock = Clock(step=1 / 60)
    env.join(clock, policy, seed=7)
    on_clock = []
    while len(on_clock) < 90:
        clock.step()
        if clock.n % env.frame_skip == 0:
            on_clock.append(clock.latest(env)["observation"])
    by_step, env2 = [], cup(max_steps=90)
    seen, _ = env2.reset(seed=7)
    for _ in range(90):
        seen, *_ = env2.step(policy(seen))
        by_step.append(seen)
    assert on_clock == by_step
