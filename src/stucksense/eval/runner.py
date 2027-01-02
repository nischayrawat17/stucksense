"""Episode runner. M1: a single rollout with timing; M5 adds seeds/triggers/CSV."""

import time
from dataclasses import dataclass, field

from stucksense.env.sim import Sim, State
from stucksense.planners.base import Planner


@dataclass
class RolloutResult:
    ticks: int
    n_robots: int
    tasks_completed: int
    ms_per_tick: float  # planning + stepping, excluding recording
    frames: list[State] = field(default_factory=list)

    @property
    def throughput(self) -> float:
        """Tasks completed per 1,000 ticks."""
        return 1000.0 * self.tasks_completed / self.ticks


def rollout(sim: Sim, planner: Planner, ticks: int, record_every: int = 0) -> RolloutResult:
    """Run ``ticks`` steps from the sim's current state. Records every Nth state if N > 0."""
    frames = [sim.state.copy()] if record_every else []
    done, elapsed = 0, 0.0
    for t in range(1, ticks + 1):
        t0 = time.perf_counter()
        _, info = sim.step(planner.plan(sim.state))
        elapsed += time.perf_counter() - t0
        done += info["tasks_completed"]
        if record_every and t % record_every == 0:
            frames.append(sim.state.copy())
    return RolloutResult(ticks, len(sim.state.pos), done, 1000.0 * elapsed / ticks, frames)
