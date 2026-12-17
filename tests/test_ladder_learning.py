"""Lane B's learner ladder (FP-111): every snippet on docs/learn/ladder/learning/ runs, and prints what its page says.

A page marks a snippet with <!-- snippet: name --> before its ```python block, and what it prints with
<!-- prints: name --> (compared exactly) or <!-- prints, varies: name --> (a computer's speed: compared with the
numbers left out) before a ```text block. "example 28" is the example's own console output."""
import os
import re
import subprocess
import sys

import pytest

from test_ladder import ROOT

PAGES = ROOT / "docs" / "learn" / "ladder" / "learning"
BLOCK = re.compile(r"<!-- (snippet|prints|prints, varies): ([^>]+?) -->\s*```(?:python|text)\n(.*?)```", re.S)


def blocks():
    found = {}
    for page in sorted(PAGES.glob("*.md")):
        for kind, name, body in BLOCK.findall(page.read_text(encoding="utf-8")):
            found.setdefault(name, {"page": page.name})[kind] = body
    return found


BLOCKS = blocks()
SNIPPETS = sorted(name for name, b in BLOCKS.items() if "snippet" in b)


def run(code: str) -> str:
    env = dict(os.environ, FUNGROUND_HEADLESS="1", PYTHONPATH=str(ROOT))
    result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, env=env,
                            timeout=600)
    assert result.returncode == 0, result.stderr[-2000:]
    return result.stdout


def without_numbers(text: str) -> list[str]:
    return [re.sub(r"[\d,.]+", "N", line) for line in text.strip().splitlines()]


def test_the_pages_have_their_snippets_and_outputs():
    assert set(SNIPPETS) == {"switch", "two ways", "crawler", "stages", "speed"}
    for name in SNIPPETS:
        assert {"prints", "prints, varies"} & set(BLOCKS[name]), f"{name}: no output quoted"


@pytest.mark.parametrize("name", SNIPPETS)
def test_each_snippet_prints_what_its_page_says(name):
    b = BLOCKS[name]
    printed = "\n".join(line for line in run(b["snippet"]).splitlines() if not line.startswith("pygame"))
    if "prints" in b:
        assert printed.strip() == b["prints"].strip()
    else:
        assert without_numbers(printed) == without_numbers(b["prints, varies"])


def test_example_28_prints_what_the_three_hour_page_says(tmp_path):
    env = dict(os.environ, FUNGROUND_HEADLESS="1")
    result = subprocess.run([sys.executable, str(ROOT / "tools" / "record_example.py"),
                             str(ROOT / "examples" / "28_keep_the_ball_in_the_cup.py"), str(tmp_path / "f.png"), "0.1"],
                            capture_output=True, text=True, env=env, timeout=300)
    assert result.returncode == 0, result.stderr[-2000:]
    for line in BLOCKS["example 28"]["prints"].strip().splitlines():
        assert line in result.stdout, line


def test_the_change_the_page_asks_for_is_refused_as_it_says():
    from funground_physics.learn import Score
    with pytest.raises(ValueError, match="quotes 2"):
        Score("+2 for every step the ball is in the cup", lambda it: 2.0)


def test_every_page_has_how_true_boxes_and_the_rhythm():
    for page in ("30_minutes.md", "3_hours.md", "3_days.md"):
        text = (PAGES / page).read_text(encoding="utf-8")
        assert "**How true is it?**" in text and "predict" in text.lower() and "**In short:**" in text
