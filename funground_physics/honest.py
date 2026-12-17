"""The honest model (core's ADR-P3): what physics tells a learner, and how far to trust it.

    world.assumptions()   what the world leaves out: soft contact, the step size, defaults in use, how bodies collide
    body.label            "ideal", "simplified", "typical" or "datasheet"
    body.assumptions()    the body's own lines
    world.problems()      what went wrong or is not known: diagnostics, engine failures, unknowns

Every number in a line's text is also in its `values`, rounded as shown, so a tool can check it and a page can
link it (`traceable()`, core's `untraced()`).

The types and the test are core's (funground.core_contracts, ADR-014, PLT-9: funground #54), imported here so every
build shares them. Without FunGround installed (a bare Python, a browser worker: FP-ADR-0024) they come from a copy of
core's module, `_core_honest.py`, kept identical by tools/sync_core_contracts.py (FP-ADR-0045). `worst()`, `sig()` and
the text helpers below are physics' own: core has none of them.
"""
from __future__ import annotations

import math

try:
    from funground.core_contracts.honest import (ABOUTS, KINDS, LABELS, Assumption, Explanation, Value, numbers_in,
                                                 untraced)
    CORE = True                     # core's own types: the same classes circuits and solids use
except ImportError:                 # no FunGround: its copy (FP-ADR-0024)
    from ._core_honest import ABOUTS, KINDS, LABELS, Assumption, Explanation, Value, numbers_in, untraced
    CORE = False

DEFAULT_SOURCE = "funground's default"

# A body's label is its worst part's. `typical` and `datasheet` say where numbers come from; `simplified` says an
# effect is left out, which matters more to a learner, so it wins.
_WORST = {"ideal": 0, "datasheet": 1, "typical": 2, "simplified": 3}

traceable = untraced                # physics' old name for core's test: the numbers no value shows; empty is good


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
