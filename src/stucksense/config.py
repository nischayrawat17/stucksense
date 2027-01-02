"""Dataclass configs loaded from YAML. Every parameter lives here, never in code."""

from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class SimConfig:
    """Simulator settings (DESIGN.md §2).

    Attributes
    ----------
    map_path : MovingAI ``.map`` file.
    n_robots : fleet size.
    seed : master seed for tasks and delays.
    p_delay : probability that a delay starts for a free robot at a tick.
    delay_min, delay_max : delay duration bounds in ticks, inclusive (uniform).
    max_ticks : default episode length in ticks.
    """

    map_path: str
    n_robots: int
    seed: int = 0
    p_delay: float = 0.0
    delay_min: int = 1
    delay_max: int = 10
    max_ticks: int = 1000

    def __post_init__(self) -> None:
        if self.n_robots < 1:
            raise ValueError("n_robots must be >= 1")
        if not 0.0 <= self.p_delay <= 1.0:
            raise ValueError("p_delay must be in [0, 1]")
        if not 1 <= self.delay_min <= self.delay_max:
            raise ValueError("need 1 <= delay_min <= delay_max")


def load_config(path: str | Path) -> SimConfig:
    """Load a ``SimConfig`` from YAML. Unknown keys raise ``TypeError``."""
    with open(path) as f:
        return SimConfig(**yaml.safe_load(f))
