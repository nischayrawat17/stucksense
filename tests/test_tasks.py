import numpy as np
import pytest

from stucksense.env.tasks import draw_goal, draw_starts

CELLS = np.arange(10, 30)


def test_goal_deterministic_and_keyed():
    assert draw_goal(0, 3, 5, CELLS, set()) == draw_goal(0, 3, 5, CELLS, set())
    goals = {draw_goal(0, 3, k, CELLS, set()) for k in range(30)}
    assert len(goals) > 5  # different k give different goals


def test_goal_avoids_taken_and_is_in_cells():
    taken = set(range(10, 29))  # only 29 left
    assert draw_goal(0, 0, 0, CELLS, taken) == 29


def test_starts_distinct():
    s = draw_starts(1, 15, CELLS)
    assert len(set(s.tolist())) == 15 and set(s.tolist()) <= set(CELLS.tolist())
    np.testing.assert_array_equal(s, draw_starts(1, 15, CELLS))
    with pytest.raises(ValueError):
        draw_starts(1, 20, CELLS)
