"""A tilt table (FP-81): tilt the floor under a body slowly until it goes over, and say at what angle.

The body is never moved by hand: a board under it turns slowly about the downhill edge of its base, and physics
alone decides when the body goes over. A low stop at that edge keeps it from sliding, so it can only tip. The
angle it goes over at is printed next to the angle its balance point predicts: atan(how far the balance point is
from the edge, over how high it is above the base).
"""
from __future__ import annotations

import math

import numpy as np

from ..honest import Assumption, Explanation, Value, sig
from ._math import quat_from_euler, quat_rotate, quat_to_matrix

TIPPED = 3.0            # degrees the body has turned on the board when it counts as going over


class TiltTable:
    """world.tilt_table(body): a board under `body`, flush with the floor, that tilts it towards +x.

    Call table.update() every frame, after world.update(). table.angle is the board's tilt now, in degrees;
    table.tipped_at is the tilt it went over at (None until then); table.predicted is what its balance point says.
    """

    def __init__(self, world, body, rate: float = 2.0, stop: float = 0.003, most: float = 80.0) -> None:
        if body.kind != "free":
            raise ValueError("a tilt table needs a free body to tilt")
        self.world, self.body = world, body
        self.rate, self.stop, self.most = float(rate), float(stop), float(most)
        points = _points(body)
        lo, hi = points.min(axis=0), points.max(axis=0)
        self.base_z = float(lo[2])
        base = points[points[:, 2] <= self.base_z + 0.001]       # what it stands on: within 1 mm of its lowest point
        self.edge_x = float(base[:, 0].max())          # the downhill edge of the base: it stays put as the board turns
        reach = float(max(hi[0] - lo[0], hi[1] - lo[1]))
        thickness = 0.004
        self._pivot = np.array([self.edge_x, float((lo[1] + hi[1]) / 2), self.base_z])
        self._board_start = np.array([self.edge_x - reach, self._pivot[1], self.base_z - thickness / 2])
        self.board = world.box(tuple(self._board_start), (2.4 * reach, 2.4 * reach, thickness), color="burlywood",
                               scripted=True, friction=1.0)
        self.board.add_box((reach + stop / 2, 0, thickness / 2 + stop / 2), (stop, 2.4 * reach, stop),
                           color="saddlebrown", friction=1.0)
        self.board.name = "tilt table"
        self._started = world.time
        self.angle = 0.0
        self.tipped_at: float | None = None
        com = np.array(body.balance_point)
        self.predicted = math.degrees(math.atan2(self.edge_x - com[0], com[2] - self.base_z))
        world._line_sources.append(self.assumptions)

    def update(self) -> None:
        """Turn the board to where it should be by now; notice when the body has gone over."""
        if self.tipped_at is None:
            self.angle = min(self.rate * (self.world.time - self._started), self.most)
        q = quat_from_euler(0, self.angle, 0)          # about +y: the far side lifts, the body leans towards +x
        centre = self._pivot + quat_rotate(q, self._board_start - self._pivot)
        self.board.move_to(tuple(float(v) for v in centre), (0, self.angle, 0))
        if self.tipped_at is None and self._turned() > TIPPED:
            self.tipped_at = self.angle

    def _turned(self) -> float:
        """How far the body has turned relative to the board, in degrees."""
        up = np.array(self.body.up)
        normal = np.array(quat_rotate(quat_from_euler(0, self.angle, 0), (0, 0, 1)))
        return math.degrees(math.acos(max(-1.0, min(1.0, float(up @ normal)))))

    def assumptions(self) -> list[Assumption]:
        return [Assumption(
            "model", "simplified",
            f"the floor tilts at {sig(self.rate)}° a second about the edge of the base, with a {sig(self.stop * 1000)} "
            f"mm stop so it tips rather than slides: slow enough that its balance alone decides when it goes over",
            [Value("rate", self.rate, "°/s"), Value("stop", float(sig(self.stop * 1000)), "mm", si=self.stop)],
            self.board.name)]

    def result(self) -> Explanation | None:
        """Once it has gone over: the angle it went over at, next to the angle its balance point predicts."""
        if self.tipped_at is None:
            return None
        return Explanation(
            "result", f"it went over at {sig(self.tipped_at)}°; its balance point predicts {sig(self.predicted)}°",
            [Value("went over at", self.tipped_at, "°"), Value("predicted", self.predicted, "°")], self.board.name)


def _points(body) -> np.ndarray:
    """The body's points in the world, from what is drawn (meshes, boxes; a ball by its bounding box)."""
    position = np.array(body.position)
    turn = np.asarray(quat_to_matrix(body.quaternion))
    points = []
    for p in body.parts:
        if p.kind == "mesh" and p.mesh is not None:
            local = p.mesh.vertices
        elif p.kind == "box":
            half = np.array(p.size) / 2
            local = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]) * half
        elif p.kind == "ball":
            r = p.size[0] / 2
            local = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]) * r
        else:
            continue
        local = np.asarray(local, float) @ np.asarray(quat_to_matrix(p.quat)).T + np.array(p.position)
        points.append(local @ turn.T + position)
    return np.vstack(points)
