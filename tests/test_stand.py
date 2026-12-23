"""FP-94 (the portfolio's SIM-27, explore): learn to stand. The stand-in figure with MG996R servos at every joint
is pushed three times; the agent moves its ankles and hips. These tests pin the environment and the measured
baselines in DD-009, not a trained policy (training takes about a minute: tools/train_stand.py)."""
import math

import pytest

pytest.importorskip("funground_physics.three")

from funground_physics.honest import Explanation, traceable  # noqa: E402
from funground_physics.learn import ENVIRONMENTS, Stand  # noqa: E402
from funground_physics.learn._learners import run_episode  # noqa: E402

STILL = lambda obs: [0.0, 0.0, 0.0, 0.0]  # noqa: E731
SEEDS = range(1, 11)


def upright(push, policy=STILL):
    return sum(run_episode(Stand(push=push), policy, seed=s) == Stand.max_steps for s in SEEDS)


def test_the_spaces_and_the_registry():
    env = Stand()
    assert ENVIRONMENTS["stand"] is Stand
    assert env.action_space.shape == (4,) and env.observation_space.shape == (10,)
    obs, _ = env.reset(seed=1)
    assert len(obs) == 10 and all(abs(x) < 0.5 for x in obs[:4])      # it starts upright and still


def test_an_action_sets_both_legs_the_same():
    env = Stand(push=0)
    env.reset(seed=1)
    env.step([0.5, -0.25, 0.0, 0.0])
    servos = env.figure.servos
    for side in ("left", "right"):
        assert servos[f"ankle pitch {side}"].target == pytest.approx(10)
        assert servos[f"ankle roll {side}"].target == pytest.approx(-5)


def test_unpushed_it_stands_the_whole_episode():
    env = Stand(push=0)
    assert run_episode(env, STILL, seed=3) == Stand.max_steps
    assert max(env.lean()) < 5


def test_standing_still_survives_a_gentle_push_but_not_the_training_push():
    assert upright(3) == 10            # DD-009: 10 of 10
    assert upright(4) <= 5             # DD-009: 3 of 10; the push the agent trains on


def test_it_falls_when_the_torso_leans_past_45_degrees():
    env = Stand(push=40)
    steps = run_episode(env, STILL, seed=1)
    assert steps < Stand.max_steps
    forward, sideways = env.lean()
    assert math.hypot(forward, sideways) > 45 or env.torso.position[2] < 0.20


def test_its_lines_are_traceable():
    env = Stand()
    for text, values in (env.reward_text, env.failure_text):
        assert traceable(Explanation("result", text, values)) == []


def test_with_knees_a_fifth_action_crouches_and_keeps_the_torso_upright():
    env = Stand(push=0, knees=True)
    assert env.action_space.shape == (5,) and env.observation_space.shape == (11,)
    env.reset(seed=1)
    env.step([0.0, 0.0, 0.0, 0.0, 0.0])                    # a crouch of 15° × (0 + 1)
    servos = env.figure.servos
    for side in ("left", "right"):
        assert servos[f"knee {side}"].target == pytest.approx(30)
        assert servos[f"hip pitch {side}"].target == pytest.approx(-15)
        assert servos[f"ankle pitch {side}"].target == pytest.approx(-15)
    assert run_episode(env, lambda obs: [0.0] * 5, seed=1) == Stand.max_steps
    assert max(map(abs, env.lean())) < 5


def test_the_shaped_reward_pays_less_for_leaning_and_says_so():
    env = Stand(push=4, shaped=True)
    assert traceable(Explanation("result", *env.reward_text)) == []
    assert "shaped" in env.reward_text[0]
    total = run_episode(env, STILL, seed=2)               # pushed, it rocks and falls: every step pays less than 1
    assert env.steps < Stand.max_steps and total < env.steps - 5
    calm = Stand(push=0, shaped=True)
    assert run_episode(calm, STILL, seed=1) > Stand.max_steps - 3   # standing still, it pays almost 1 a step


def test_a_longer_heel_is_a_stated_change_to_the_figure():
    from funground_physics import three
    from funground_physics.figure import Figure, stand_in
    from funground_physics.honest import traceable as trace
    assert stand_in().changes == ()
    world = three.World()
    world.ground()
    figure = Figure(world, stand_in(heel=0.06))
    stated = [line for line in figure.lines() if "stated change" in line.text]
    assert len(stated) == 1 and "6 cm" in stated[0].text and "4 cm" in stated[0].text
    assert trace(stated[0]) == []
    assert figure.mass == pytest.approx(Figure(three.World(), stand_in()).mass)


def test_with_a_6_cm_heel_standing_still_survives_the_training_push():
    def stood(seed):
        env = Stand(push=4, heel=0.06)
        run_episode(env, STILL, seed=seed)
        return env.steps == Stand.max_steps and not env.done()
    assert sum(stood(s) for s in SEEDS) == 10            # DD-009 step 4: 10 of 10, where the 4 cm heel stands 3


def test_a_push_5_along_the_feet_cannot_be_caught_with_ankles_and_hips():
    """FP-98: seed 2's first push (344°) tips the 6 cm-heel figure forward; standing still falls, and so does the
    strongest response there is: ankles and hips at the ends of their travel the moment it leans 3°."""
    class FullTravel(Stand):
        RANGE = 60.0

    def lasts(env_class, ankle, hip):
        env = env_class(push=5, heel=0.06)
        obs, _ = env.reset(seed=2)
        while True:
            lean = obs[0] * 30
            way = (1 if lean > 0 else -1) if abs(lean) > 3 else 0
            obs, _, terminated, truncated, _ = env.step([ankle * way, 0.0, hip * way, 0.0])
            if terminated or truncated:
                return env.steps, terminated

    still = lasts(Stand, 0, 0)
    assert still[1] and still[0] < 100                        # it falls within a second of the push at 2 s
    for ankle in (-1, 1):
        for hip in (-1, 1):
            steps, fell = lasts(FullTravel, ankle, hip)
            assert fell and steps <= still[0] + 3            # a tenth of a second longer, at best


def test_a_push_can_last_longer_and_a_push_of_no_time_is_refused():
    """FP-101: push_seconds makes a push a shove; the default stays SIM-27's 0.1 s kick."""
    def pushed_at(env, t):
        env.reset(seed=1)
        while env.world.time < t:
            _, _, _, _, info = env.step(STILL(None))
        return info["pushed"]

    assert not pushed_at(Stand(push=1.5), 2.5)
    assert pushed_at(Stand(push=1.5, push_seconds=1.0), 2.5)
    with pytest.raises(ValueError):
        Stand(push_seconds=0)


def test_one_scripted_step_catches_some_falls_and_causes_others():
    """FP-101 (SIM-30 path step 1): the scripted step of tools/scripted_step.py, on SIM-27's push 4 with the heel as
    built. Seed 2: standing still falls, the step stands. Seed 5: standing still stands, the step falls. On seeds
    1-40 it stands on 4 of the 27 falls, far short of half, and falls on 8 of the 13 that stood (DD-010)."""
    import importlib.util

    from test_ladder import ROOT

    spec = importlib.util.spec_from_file_location("scripted_step", ROOT / "tools" / "scripted_step.py")
    step = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(step)
    assert step.run(2)[1] and not step.run(2, step.SETTING)[1]
    assert not step.run(5)[1] and step.run(5, step.SETTING)[1]


def test_a_what_if_body_says_it_is_not_the_built_figure():
    """FP-102: tools/body_what_ifs.py changes the stand-in in code, one thing (or two) at a time. Each change is a
    line saying "what-if, not the built figure", with its numbers traceable; the built figure has none."""
    import importlib.util
    import sys

    from test_ladder import ROOT

    from funground_physics.figure import Figure
    from funground_physics.three import World

    sys.path.insert(0, str(ROOT / "tools"))
    spec = importlib.util.spec_from_file_location("body_what_ifs", ROOT / "tools" / "body_what_ifs.py")
    what_ifs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(what_ifs)

    def lines(what, value):
        figure = Figure(World(gravity=9.8), what_ifs.rig(what, value))
        return [line for line in figure.lines() if "what-if" in line.text]

    assert lines("as built", None) == []
    wide = lines("foot width + leg spacing", (0.08, 0.055))
    assert [line.text.split(": ", 1)[1] for line in wide] == [
        "what-if, not the built figure: the foot width is 8 cm, not 5 cm",
        "what-if, not the built figure: the leg spacing is 5.5 cm, not 4.5 cm"]
    assert all(traceable(line) == [] for line in wide)
    bones = {b.name: b for b in what_ifs.rig("foot width + leg spacing", (0.08, 0.055)).bones}
    assert bones["foot left"].size[1] == pytest.approx(0.08) and bones["foot right"].start[1] == pytest.approx(-0.055)
