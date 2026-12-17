"""FP-89 (the portfolio's SIM-7): balance by hand, then a controller, then trained, as example 24 and
docs/learn/ladder/3_hours_balance.md show it. The numbers here are the ones the page gives."""
import os

import pytest

from test_ladder import ROOT

pytest.importorskip("funground")


def sketch(change=None) -> dict:
    """Example 24's own source, without a window, with one line changed as the page asks."""
    os.environ.setdefault("FUNGROUND_HEADLESS", "1")
    source = (ROOT / "examples" / "24_balance_three_ways.py").read_text(encoding="utf-8")
    if change:
        assert change[0] in source, f"the page's line {change[0]!r} is not in example 24"
        source = source.replace(*change)
    ns = {"__name__": "ladder"}
    exec(compile(source.rpartition("f.run()")[0], "24_balance_three_ways.py", "exec"), ns)
    return ns


def episodes(ns, who: str, n: int) -> list[float]:
    player = ns["players"][who]
    while len(player.results) < n:
        player.advance(1 / 60)
    return [ns["seconds"](r) for r in player.results[:n]]


@pytest.fixture(scope="module")
def as_shipped():
    return sketch()


def test_the_controller_with_d_and_the_trained_policy_balance_every_start(as_shipped):
    assert episodes(as_shipped, "controller", 10) == [pytest.approx(500 / 30)] * 10
    assert episodes(as_shipped, "trained", 10) == [pytest.approx(500 / 30)] * 10


def test_p_alone_falls_within_seconds():
    times = episodes(sketch(("KD = 0.5 ", "KD = 0.0 ")), "controller", 10)
    assert sum(times) / 10 == pytest.approx(3.9, abs=0.05)                # the page's 3.9 s
    assert min(times) == pytest.approx(2.3, abs=0.05) and max(times) == pytest.approx(5.2, abs=0.05)


def test_the_trained_policy_was_tested_on_starts_it_never_trained_on(as_shipped):
    lines = " ".join(as_shipped["lines"])
    assert "from 1000 to 1509" in lines and "659 of 762 episodes failed" in lines   # FP-96: 1500+ are its check
    assert as_shipped["SEED"] == 1                                         # the test starts: 1, 2, 3, ...


def test_the_verdict_compares_only_starts_both_have_played(as_shipped):
    ns = as_shipped
    you, trained = ns["players"]["you"], ns["players"]["trained"]
    saved = you.results, trained.results
    try:
        you.results, trained.results = [], [500.0]
        assert ns["verdict"]().startswith("play an episode yourself")
        you.results, trained.results = [90.0, 150.0, 30.0], [500.0, 500.0]
        assert ns["fair"]("you", "trained") == (2, pytest.approx(4.0), pytest.approx(500 / 30))
        assert ns["verdict"]() == ("on the same 2 starts, the trained policy balances longer than you: "
                                   "16.7 s against 4.0 s")
    finally:
        you.results, trained.results = saved


def test_every_player_starts_from_the_same_seed(as_shipped):
    from funground_physics.learn import Balance
    assert {p._seed for p in as_shipped["players"].values()} == {1}       # episode k: seed 1 + k, for all three
    first = [Balance().reset(seed=1)[0] for _ in range(3)]
    assert first[0] == first[1] == first[2]                               # the same seed, the same start


def test_the_kick_test_tells_apart_two_players_who_both_reach_the_limit(as_shipped):
    kicks = as_shipped["kicks"]
    assert sum(kicks["controller"]) / 10 == 72 and sum(kicks["trained"]) / 10 == 55        # the page's numbers
    assert (min(kicks["controller"]), max(kicks["controller"])) == (60, 80)
    assert (min(kicks["trained"]), max(kicks["trained"])) == (40, 70)
    assert "controller 72 °/s, trained 55 °/s" in as_shipped["kick_line"]


def test_a_tie_at_the_limit_is_said_to_be_the_limit(as_shipped):
    ns = as_shipped
    you, trained = ns["players"]["you"], ns["players"]["trained"]
    saved = you.results, trained.results
    try:
        you.results, trained.results = [500.0, 500.0], [500.0, 500.0]
        assert "whole 16.7 s episode: time cannot tell you apart" in ns["verdict"]()
    finally:
        you.results, trained.results = saved
