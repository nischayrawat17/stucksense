"""MovingAI grid maps: free mask, 4-neighbors, cell indexing and BFS distance tables.

Cells are addressed by a flat index ``v = row * width + col``.
"""

from collections import deque
from pathlib import Path

import numpy as np

FREE_CHARS = frozenset(".GS")


class Grid:
    """A 4-connected grid map.

    Attributes
    ----------
    height, width : map size in cells.
    free : (height, width) bool array, True where a robot may stand.
    neighbors : list indexed by flat cell; the free 4-neighbors of each free cell
        (empty tuple for blocked cells), in the order up, down, left, right.
    """

    def __init__(self, free: np.ndarray):
        self.free = np.asarray(free, dtype=bool)
        self.height, self.width = self.free.shape
        self.unreachable = self.height * self.width  # sentinel distance, larger than any path
        flat = self.free.ravel()
        self.neighbors: list[tuple[int, ...]] = []
        for v in range(flat.size):
            r, c = divmod(v, self.width)
            nbrs = ()
            if flat[v]:
                cand = ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1))
                nbrs = tuple(
                    rr * self.width + cc
                    for rr, cc in cand
                    if 0 <= rr < self.height and 0 <= cc < self.width and self.free[rr, cc]
                )
            self.neighbors.append(nbrs)
        self._dist_cache: dict[int, np.ndarray] = {}

    @classmethod
    def from_file(cls, path: str | Path) -> "Grid":
        """Parse a MovingAI ``.map`` file."""
        lines = Path(path).read_text().splitlines()
        header = dict(line.split(maxsplit=1) for line in lines[:3])
        h, w = int(header["height"]), int(header["width"])
        assert lines[3].strip() == "map", f"{path}: expected 'map' on line 4"
        rows = lines[4 : 4 + h]
        assert len(rows) == h and all(len(r) >= w for r in rows), f"{path}: bad map body"
        return cls(np.array([[ch in FREE_CHARS for ch in row[:w]] for row in rows]))

    def index(self, row: int, col: int) -> int:
        """(row, col) -> flat cell index."""
        return row * self.width + col

    def coords(self, v: int) -> tuple[int, int]:
        """Flat cell index -> (row, col)."""
        return divmod(int(v), self.width)

    def dist(self, goal: int) -> np.ndarray:
        """Shortest-path distance (ticks) from every cell to ``goal``, cached per goal.

        Returns a flat int32 array of length ``height * width``; blocked and unreachable
        cells hold ``self.unreachable``. Because moves are reversible, a BFS outward from
        the goal gives every cell's distance *to* the goal.
        """
        d = self._dist_cache.get(goal)
        if d is None:
            d = np.full(self.height * self.width, self.unreachable, dtype=np.int32)
            d[goal] = 0
            queue = deque([goal])
            while queue:
                v = queue.popleft()
                dv = d[v] + 1
                for u in self.neighbors[v]:
                    if d[u] > dv:  # unvisited cells still hold the sentinel
                        d[u] = dv
                        queue.append(u)
            self._dist_cache[goal] = d
        return d

    def largest_component(self) -> np.ndarray:
        """Flat indices of the largest 4-connected free region, sorted ascending.

        Robots and goals are drawn from here so every goal is reachable.
        """
        seen = np.zeros(self.height * self.width, dtype=bool)
        best: list[int] = []
        for s in np.flatnonzero(self.free.ravel()):
            if seen[s]:
                continue
            seen[s] = True
            comp, stack = [int(s)], [int(s)]
            while stack:
                for u in self.neighbors[stack.pop()]:
                    if not seen[u]:
                        seen[u] = True
                        comp.append(u)
                        stack.append(u)
            if len(comp) > len(best):
                best = comp
        return np.array(sorted(best), dtype=np.int64)
