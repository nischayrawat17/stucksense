"""Planner interface (DESIGN.md §3): ``Planner.plan(state) -> actions``."""

from abc import ABC, abstractmethod

import numpy as np

from stucksense.env.sim import State


class Planner(ABC):
    @abstractmethod
    def plan(self, state: State) -> np.ndarray:
        """Next cell (flat index) for every robot; the current cell means wait."""
