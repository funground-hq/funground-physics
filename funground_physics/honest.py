"""The honest model (core's ADR-P3): what physics tells a learner, and how far to trust it.

    world.assumptions()   what the world leaves out: soft contact, the step size, defaults in use, how bodies collide
    body.label            "ideal", "simplified", "typical" or "datasheet"
    body.assumptions()    the body's own lines
    world.problems()      what went wrong or is not known: diagnostics, engine failures, unknowns

Every number in a line's text is also in its `values`, rounded as shown, so a tool can check it and a page can
link it (`traceable()`).

These types are a stand-in for core's module (ADR-P3 §5: one module, no engine imported). They have the same
names and fields, so when core's arrives, physics imports it instead and nothing else changes.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass

LABELS = ("ideal", "simplified", "typical", "datasheet")
ABOUTS = ("model", "view", "collision", "print")
KINDS = ("result", "diagnostic", "engine failure", "unknown")
DEFAULT_SOURCE = "funground's default"

# A body's label is its worst part's. `typical` and `datasheet` say where numbers come from; `simplified` says an
# effect is left out, which matters more to a learner, so it wins.
_WORST = {"ideal": 0, "datasheet": 1, "typical": 2, "simplified": 3}


@dataclass(frozen=True)
class Value:
    """A number quoted in a sentence: its name, the value and unit as the text shows them, where it came from."""
    name: str
    value: float
    unit: str = ""
    source: str | None = None       # "funground's default", "a common filament", a datasheet...
    si: float | None = None         # the same number in SI, for tools; the traceability test never reads it


@dataclass(frozen=True)
class Assumption:
    """One line of what a model leaves out (ADR-P3 §3). `subject` names the object it is about ("world", a body)."""
    about: str
    label: str
    text: str
    values: tuple[Value, ...] = ()
    subject: str = ""

    def __post_init__(self) -> None:
        if self.about not in ABOUTS:
            raise ValueError(f"about is one of {ABOUTS}")
        if self.label not in LABELS:
            raise ValueError(f"label is one of {LABELS}")
        object.__setattr__(self, "values", tuple(self.values))

    def __str__(self) -> str:
        return f"{self.subject}: {self.text}" if self.subject else self.text


@dataclass(frozen=True)
class Explanation:
    """One sentence for a learner (ADR-P3 §2): a result, a diagnostic, an engine failure or an unknown."""
    kind: str
    text: str
    values: tuple[Value, ...] = ()
    subject: str = ""
    step: int | None = None         # the step it was found at, for problems found while running
    status: str | None = None       # an engine failure's own status, e.g. "mjWARN_BADQACC"

    def __post_init__(self) -> None:
        if self.kind not in KINDS:
            raise ValueError(f"kind is one of {KINDS}")
        object.__setattr__(self, "values", tuple(self.values))

    def __str__(self) -> str:
        return f"{self.subject}: {self.text}" if self.subject else self.text


def worst(labels) -> str:
    """The worst of some labels ("ideal" for none)."""
    return max(labels, key=_WORST.__getitem__, default="ideal")


def sig(x: float, figures: int = 3) -> str:
    """A number as a learner reads it: three significant figures, no trailing zeros, no exponent."""
    x = float(x)
    if x == 0 or not math.isfinite(x):
        return "0" if x == 0 else str(x)
    decimals = max(figures - 1 - math.floor(math.log10(abs(x))), 0)
    text = f"{round(x, decimals):.{decimals}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


_NUMBER = re.compile(r"(?<![\w.#])-?\d+(?:,\d{3})*(?:\.\d+)?")
_QUOTED = re.compile(r'"[^"]*"')


def traceable(item: Assumption | Explanation) -> list[str]:
    """The numbers in the text that no value accounts for, rounded as shown (ADR-P3 §4). Empty is good.

    Numbers inside names ("mjWARN_BADQACC", "box #3") are not counted: only numbers standing alone. Nor are
    numbers inside double quotes: those are an engine's own words, quoted as it gave them."""
    missing = []
    for match in _NUMBER.finditer(_QUOTED.sub("", item.text)):
        shown = match.group().replace(",", "")
        decimals = len(shown.split(".")[1]) if "." in shown else 0
        number = float(shown)
        if not any(_shows(v.value, number, decimals) for v in item.values):
            missing.append(match.group())
    return missing


def _shows(value: float, number: float, decimals: int) -> bool:
    if round(float(value), decimals) == number:
        return True
    return sig(value) == (f"{number:.{decimals}f}" if decimals else str(int(number)))


def mass_text(kg: float) -> tuple[str, Value]:
    """A mass as a learner reads it (g under 1 kg) and its Value."""
    if kg < 1:
        return f"{sig(kg * 1000)} g", Value("mass", float(sig(kg * 1000)), "g", si=kg)
    return f"{sig(kg)} kg", Value("mass", float(sig(kg)), "kg", si=kg)


def volume_text(m3: float, name: str = "volume") -> tuple[str, Value]:
    """A volume as a learner reads it (cm³ under a litre, else L) and its Value."""
    if m3 < 1e-3:
        return f"{sig(m3 * 1e6)} cm³", Value(name, float(sig(m3 * 1e6)), "cm³", si=m3)
    return f"{sig(m3 * 1e3)} L", Value(name, float(sig(m3 * 1e3)), "L", si=m3)


def step_line(h: float) -> Assumption:
    per_second = round(1 / h)
    if abs(per_second * h - 1) < 1e-9:
        return Assumption("model", "simplified", f"time moves in {per_second} steps a second; anything quicker "
                          "than a step is not seen", [Value("steps a second", per_second, "/s", si=per_second)],
                          "world")
    return Assumption("model", "simplified", f"time moves in steps of {sig(h * 1000)} ms; anything quicker than a "
                      "step is not seen", [Value("step", float(sig(h * 1000)), "ms", si=h)], "world")
