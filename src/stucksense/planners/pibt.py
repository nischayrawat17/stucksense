"""PIBT: Priority Inheritance with Backtracking (Okumura et al., AIJ 2022), one step.

Robots plan in priority order. Each takes its best free cell (closest to its goal). If a
robot that has not planned yet stands there, it inherits the planner's priority and must
move away first (recursive call). If that robot has nowhere to go, the caller backtracks
and tries its next-best cell. A robot that runs out of options waits.

Priority: ticks since the current goal was assigned (older = higher), ties by lower id.
Delayed robots are pinned to their cell before planning starts.
"""

import numpy as np

from stucksense.env.grid import Grid
from stucksense.env.sim import State
from stucksense.planners.base import Planner

NIL = -1


class PIBT(Planner):
    def __init__(self, grid: Grid):
        self.grid = grid

    def plan(self, state: State) -> np.ndarray:
        n = len(state.pos)
        self._pos = state.pos.tolist()
        self._dist = [self.grid.dist(g) for g in state.goal.tolist()]
        self._next = [NIL] * n
        self._occ_now = {p: i for i, p in enumerate(self._pos)}
        self._occ_next: dict[int, int] = {}

        for i in np.flatnonzero(state.delay_remaining > 0).tolist():
            self._next[i] = self._pos[i]
            self._occ_next[self._pos[i]] = i

        for i in sorted(range(n), key=lambda i: (state.goal_tick[i], i)):
            if self._next[i] == NIL:
                self._pibt(i, NIL)
        return np.array(self._next, dtype=np.int64)

    def _pibt(self, i: int, pusher: int) -> bool:
        """Plan robot ``i``; ``pusher`` is the robot that wants i's cell (or NIL).

        Returns False if ``i`` could not move out of the way (it then waits).
        """
        p, d = self._pos[i], self._dist[i]
        cands = [p, *self.grid.neighbors[p]]
        if pusher == NIL:
            cands.sort(key=lambda v: (d[v], v))
        else:  # equally good for me? step out of the pusher's way
            dp = self._dist[pusher]
            cands.sort(key=lambda v: (d[v], -dp[v], v))

        for v in cands:
            if v in self._occ_next:  # someone already claimed v
                continue
            j = self._occ_now.get(v, NIL)
            if j != NIL and j != i and self._next[j] == p:  # would swap with j
                continue
            self._next[i] = v
            self._occ_next[v] = i
            if j != NIL and j != i and self._next[j] == NIL and not self._pibt(j, i):
                continue  # j is stuck (and now holds v); try my next cell
            return True

        self._next[i] = p
        self._occ_next[p] = i
        return False
