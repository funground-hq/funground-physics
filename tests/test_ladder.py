"""The learner ladder's paths, run end to end as a learner would follow them (Sprint 12)."""
import os
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def run_sketch(name: str, frames: int, change: tuple[str, str] | None = None, each=None) -> dict:
    """Run an example's own source without a window: setup(), then world.update() for `frames` frames. `change`
    edits one line of its source, as the page asks the learner to."""
    os.environ.setdefault("FUNGROUND_HEADLESS", "1")
    source = (ROOT / "examples" / name).read_text(encoding="utf-8")
    if change is not None:
        assert change[0] in source, f"the page's line {change[0]!r} is not in {name}"
        source = source.replace(change[0], change[1])
    ns = {"__name__": "ladder"}
    exec(compile(source.rpartition("f.run()")[0], name, "exec"), ns)
    ns["setup"]()
    for _ in range(frames):
        ns["world"].update(1 / 60)
        if each is not None:
            each(ns)
    return ns


# ---- 30 minutes: change one value, see the effect (FP-82)

def bounces(value: float) -> list[float]:
    ns = run_sketch("21_change_one_value.py", 60 * 6, ("BOUNCE = 0.6 ", f"BOUNCE = {value} "),
                    each=lambda ns: ns["watch"]())
    return ns["heights"]


def test_thirty_minutes_changing_bounce_changes_how_high_it_comes_back():
    high, middle, low = bounces(0.9)[0], bounces(0.6)[0], bounces(0.3)[0]
    assert high > middle > low > 0                        # what the page tells the learner to look for
    assert high > 2 * middle and middle > 3 * low         # big enough to see at a glance


@pytest.mark.parametrize("value", [0.9, 0.6, 0.3])
def test_thirty_minutes_the_heights_follow_the_bounce_squared(value):
    # For the 3-hour rung: a bounce keeps `value` of the speed, so value² of the height (3 m to start).
    assert bounces(value)[0] == pytest.approx(3.0 * value ** 2, rel=0.1)
