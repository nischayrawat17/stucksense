"""Seeded lifelong task generator (DESIGN.md §2, Task).

A task is a pickup goal then a drop-off goal. Each goal is one draw, keyed by
``(seed, robot_id, k)`` where ``k`` counts the goals that robot has been given, so robot
i's k-th goal does not depend on when other robots finished their tasks (useful for
shadow runs). The only coupling is rejection: no two robots share a current goal.
"""

import numpy as np

_TASK_STREAM = 1
_START_STREAM = 2


def draw_goal(seed: int, robot_id: int, k: int, cells: np.ndarray, taken: set[int]) -> int:
    """Robot ``robot_id``'s ``k``-th goal: a uniform cell from ``cells`` not in ``taken``.

    ``taken`` holds the other robots' current goals and the robot's own cell.
    Requires ``len(taken) < len(cells)``.
    """
    rng = np.random.default_rng([seed, _TASK_STREAM, robot_id, k])
    while True:
        g = int(cells[rng.integers(len(cells))])
        if g not in taken:
            return g


def draw_starts(seed: int, n_robots: int, cells: np.ndarray) -> np.ndarray:
    """Distinct start cells for ``n_robots`` robots."""
    if n_robots >= len(cells):
        raise ValueError(f"{n_robots} robots need more than {len(cells)} free cells")
    rng = np.random.default_rng([seed, _START_STREAM])
    return rng.choice(cells, size=n_robots, replace=False).astype(np.int64)
