"""The problems a world has found (FP-80): each reported once, in the order found, and to world.on_problem."""
from __future__ import annotations

from .honest import Explanation


class Watch:
    """The problems a world has found, and what it needs to find the next ones."""

    def __init__(self) -> None:
        self.found: list[Explanation] = []
        self._keys: set = set()
        self._data = None                   # the MjData the counts below belong to
        self._counts = None                 # MuJoCo's warning counters at the last step
        self._saturated: dict = {}          # joint -> steps in a row at full strength

    def report(self, world, key, explanation: Explanation) -> None:
        if key in self._keys:
            return
        self._keys.add(key)
        self.found.append(explanation)
        if world.on_problem is not None:
            world.on_problem(explanation)
