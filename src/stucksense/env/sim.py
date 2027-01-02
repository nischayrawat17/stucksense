"""Lifelong warehouse simulator: ``reset`` / ``step`` / ``fork`` (DESIGN.md §2-3).

An action is the robot's next cell (flat index); staying put means waiting.
"""

import copy
from dataclasses import dataclass, fields

import numpy as np

from stucksense.config import SimConfig
from stucksense.env.delays import draw_delays
from stucksense.env.grid import Grid
from stucksense.env.tasks import draw_goal, draw_starts


class ConflictError(RuntimeError):
    """An action set that breaks the movement rules (vertex/edge conflict, illegal move)."""


@dataclass
class State:
    """Fleet state at one tick. All arrays have one entry per robot.

    Attributes
    ----------
    tick : current tick.
    pos : flat cell index.
    goal : current goal cell (pickup while ``phase == 0``, drop-off while ``phase == 1``).
    phase : 0 = heading to pickup, 1 = heading to drop-off.
    goals_given : number of goals assigned so far (keys the task draws).
    goal_tick : tick the current goal was assigned (PIBT priority = ticks since then).
    delay_remaining : ticks the robot must still wait; > 0 means it cannot move.
    last_progress_tick : last tick the robot's distance to its goal decreased.
    tasks_done : completed drop-offs.
    """

    tick: int
    pos: np.ndarray
    goal: np.ndarray
    phase: np.ndarray
    goals_given: np.ndarray
    goal_tick: np.ndarray
    delay_remaining: np.ndarray
    last_progress_tick: np.ndarray
    tasks_done: np.ndarray

    def copy(self) -> "State":
        return State(**{f.name: copy.copy(getattr(self, f.name)) for f in fields(self)})


class Sim:
    """Deterministic lifelong multi-robot simulator.

    Usage: ``sim = Sim(cfg); state = sim.reset(); state, info = sim.step(actions)``.
    """

    def __init__(self, cfg: SimConfig, grid: Grid | None = None):
        self.cfg = cfg
        self.grid = grid if grid is not None else Grid.from_file(cfg.map_path)
        self.cells = self.grid.largest_component()
        self.ids = np.arange(cfg.n_robots)
        self.state: State

    def reset(self) -> State:
        """Place robots on distinct random cells and give each its first goal."""
        n, seed = self.cfg.n_robots, self.cfg.seed
        pos = draw_starts(seed, n, self.cells)
        goal = np.full(n, -1, dtype=np.int64)
        for i in range(n):
            goal[i] = draw_goal(seed, i, 0, self.cells, set(goal[:i].tolist()) | {int(pos[i])})
        zeros = np.zeros(n, dtype=np.int64)
        self.state = State(
            tick=0,
            pos=pos,
            goal=goal,
            phase=zeros.copy(),
            goals_given=np.ones(n, dtype=np.int64),
            goal_tick=zeros.copy(),
            delay_remaining=self._new_delays(0),
            last_progress_tick=zeros.copy(),
            tasks_done=zeros.copy(),
        )
        return self.state

    def step(self, actions: np.ndarray) -> tuple[State, dict]:
        """Move every robot to ``actions[i]``, then update tasks and delays.

        Raises ``ConflictError`` on a vertex conflict, a swap, a non-adjacent or blocked
        move, or a delayed robot that moves.
        """
        s = self.state
        actions = np.asarray(actions, dtype=np.int64)
        self._check(actions)

        # progress: distance to the current goal decreased
        for i in np.flatnonzero(actions != s.pos):
            d = self.grid.dist(int(s.goal[i]))
            if d[actions[i]] < d[s.pos[i]]:
                s.last_progress_tick[i] = s.tick + 1
        moved = int((actions != s.pos).sum())
        s.pos = actions.copy()
        s.delay_remaining = np.maximum(s.delay_remaining - 1, 0)
        s.tick += 1

        completed = 0
        for i in np.flatnonzero(s.pos == s.goal):
            if s.phase[i] == 1:
                s.tasks_done[i] += 1
                completed += 1
            s.phase[i] ^= 1
            taken = set(s.goal.tolist()) | {int(s.pos[i])}
            s.goal[i] = draw_goal(self.cfg.seed, int(i), int(s.goals_given[i]), self.cells, taken)
            s.goals_given[i] += 1
            s.goal_tick[i] = s.tick

        free = s.delay_remaining == 0
        s.delay_remaining[free] = self._new_delays(s.tick)[free]
        return s, {"tick": s.tick, "tasks_completed": completed, "moved": moved}

    def fork(self) -> "Sim":
        """An independent copy that shares the (read-only) grid and distance cache."""
        other = copy.copy(self)
        other.state = self.state.copy()
        return other

    def _new_delays(self, tick: int) -> np.ndarray:
        c = self.cfg
        return draw_delays(c.seed, self.ids, tick, c.p_delay, c.delay_min, c.delay_max)

    def _check(self, actions: np.ndarray) -> None:
        s = self.state
        if actions.shape != s.pos.shape:
            raise ConflictError(f"expected {s.pos.shape} actions, got {actions.shape}")
        for i, (p, a) in enumerate(zip(s.pos.tolist(), actions.tolist(), strict=True)):
            if a != p and (a not in self.grid.neighbors[p] or s.delay_remaining[i] > 0):
                why = "is delayed" if s.delay_remaining[i] > 0 else "non-adjacent/blocked"
                raise ConflictError(f"tick {s.tick}: robot {i} {p}->{a} {why}")
        cells, counts = np.unique(actions, return_counts=True)
        if (counts > 1).any():
            raise ConflictError(f"tick {s.tick}: vertex conflict at cells {cells[counts > 1]}")
        occupant = {p: i for i, p in enumerate(s.pos.tolist())}
        for i in np.flatnonzero(actions != s.pos):
            j = occupant.get(int(actions[i]))
            if j is not None and actions[j] == s.pos[i]:
                raise ConflictError(f"tick {s.tick}: robots {i} and {j} swap")


_ARROWS = {(-1, 0): "↑", (1, 0): "↓", (0, -1): "←", (0, 1): "→", (0, 0): "·"}


def actions_to_arrows(grid: Grid, positions: np.ndarray, actions: np.ndarray) -> str:
    """Debug string, one char per robot: ↑ ↓ ← → for a move, · for a wait."""
    out = []
    for p, a in zip(positions.tolist(), actions.tolist(), strict=True):
        if a != p and a not in grid.neighbors[p]:
            raise ValueError(f"{p}->{a} is not a 4-neighbor move")
        (r0, c0), (r1, c1) = grid.coords(p), grid.coords(a)
        out.append(_ARROWS[(r1 - r0, c1 - c0)])
    return "".join(out)
