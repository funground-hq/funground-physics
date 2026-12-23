"""FP-107 (SIM-28): the pieces of tools/search_beside_reward.py (the comparison itself takes minutes; DD-015)."""
import importlib.util

from test_ladder import ROOT

spec = importlib.util.spec_from_file_location("search_beside_reward", ROOT / "tools" / "search_beside_reward.py")
sbr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sbr)


def test_each_seed_has_its_own_ground_and_body_and_keeps_them():
    env = sbr.Crawl()
    rhythm = sbr.Rhythm(1, 90)
    first = [sbr.distance(env, rhythm, s) for s in (1, 2, 3)]
    assert len(set(first)) == 3                                    # different grounds, different distances
    assert [sbr.distance(env, rhythm, s) for s in (1, 2, 3)] == first


def test_preparing_is_counted_and_testing_is_not():
    sbr.episodes.clear(), sbr.steps.clear()
    env = sbr.Crawl("someone")
    sbr.distance(env, lambda o: [0.0, 0.0], 1000)
    sbr.distance(sbr.Crawl(), lambda o: [0.0, 0.0], 1)
    assert sbr.episodes == {"someone": 1} and sbr.steps["someone"] == env.max_steps


def test_unseeded_resets_follow_on_from_their_own_range():
    env = sbr.Crawl(unseeded_from=100000)
    env.reset(), env.reset()
    assert env.next_seed == 100002


def test_the_sign_test_is_two_sided():
    assert sbr.sign_test(0, 0) == 1.0 and sbr.sign_test(5, 5) == 1.0
    assert abs(sbr.sign_test(10, 0) - 2 / 1024) < 1e-15 and sbr.sign_test(10, 0) == sbr.sign_test(0, 10)


def test_the_evolution_strategy_returns_a_policy_and_keeps_the_budget():
    sbr.episodes.clear()
    policy = sbr.es(sbr.Crawl("ES"), generations=2, offspring=3, parents=2, episodes_each=1, check=1)
    assert len(policy.weights) == sbr.LinearPolicy.for_env(sbr.Crawl()).size
    assert sbr.episodes["ES"] == (1 + 3) + (2 + 3) + 2              # gen 0 from one start, gen 1, the check


def test_without_stable_baselines3_ppo_is_skipped_and_says_why(monkeypatch, capsys):
    import builtins
    real = builtins.__import__

    def no_sb3(name, *args, **kwargs):
        if name.split(".")[0] == "stable_baselines3":
            raise ImportError(name)
        return real(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", no_sb3)
    assert sbr.ppo_installed() is False
    said = capsys.readouterr().out
    assert "PPO: skipped" in said and "FP-ADR-0049" in said and "Optional: PPO" in said
