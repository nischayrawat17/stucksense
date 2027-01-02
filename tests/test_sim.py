import numpy as np
import pytest

from stucksense.config import SimConfig
from stucksense.env.grid import Grid
from stucksense.env.sim import ConflictError, Sim, actions_to_arrows

ROOM = "maps/test/room5.map"


def make_sim(n=2, p_delay=0.0, seed=0, map_path=ROOM):
    sim = Sim(SimConfig(map_path=map_path, n_robots=n, seed=seed, p_delay=p_delay))
    sim.reset()
    return sim


def place(sim, pos, goal):
    sim.state.pos = np.array(pos, dtype=np.int64)
    sim.state.goal = np.array(goal, dtype=np.int64)


def test_vertex_conflict_raises():
    sim = make_sim()
    place(sim, [0, 2], [24, 23])
    with pytest.raises(ConflictError, match="vertex"):
        sim.step(np.array([1, 1]))


def test_swap_raises():
    sim = make_sim()
    place(sim, [0, 1], [24, 23])
    with pytest.raises(ConflictError, match="swap"):
        sim.step(np.array([1, 0]))


def test_following_is_allowed():
    sim = make_sim()
    place(sim, [0, 1], [24, 23])
    sim.step(np.array([1, 2]))  # robot 0 moves into the cell robot 1 is leaving


def test_illegal_move_raises():
    sim = make_sim()
    place(sim, [0, 12], [24, 23])
    with pytest.raises(ConflictError, match="non-adjacent"):
        sim.step(np.array([2, 12]))  # jump of two cells


def test_delayed_robot_cannot_move():
    sim = make_sim()
    place(sim, [0, 12], [24, 23])
    sim.state.delay_remaining[:] = [3, 0]
    with pytest.raises(ConflictError, match="delayed"):
        sim.step(np.array([1, 12]))
    state, _ = sim.step(np.array([0, 13]))  # waiting is fine
    assert state.pos[0] == 0 and state.delay_remaining[0] == 2


def test_task_completes_and_new_goal_assigned():
    sim = make_sim()
    place(sim, [0, 12], [1, 23])
    sim.state.phase[:] = [1, 0]  # robot 0 is one step from its drop-off
    state, info = sim.step(np.array([1, 12]))
    assert info["tasks_completed"] == 1 and state.tasks_done[0] == 1
    assert state.phase[0] == 0 and state.goal[0] != 1 and state.goal[0] != state.goal[1]
    assert state.goal_tick[0] == 1 and state.last_progress_tick[0] == 1


def test_pickup_switches_to_dropoff():
    sim = make_sim()
    place(sim, [0, 12], [1, 23])
    state, info = sim.step(np.array([1, 12]))
    assert info["tasks_completed"] == 0 and state.phase[0] == 1


def random_legal_actions(sim, rng):
    """Each robot tries a random neighbor; losers of a clash wait. Keeps it legal."""
    s = sim.state
    nxt = s.pos.copy()
    taken = set(s.pos.tolist())
    for i in rng.permutation(len(s.pos)):
        if s.delay_remaining[i] > 0:
            continue
        nbrs = sim.grid.neighbors[int(s.pos[i])]
        a = nbrs[rng.integers(len(nbrs))]
        if a not in taken:  # only move into currently empty cells: no swaps, no clashes
            taken.discard(int(s.pos[i]))
            taken.add(a)
            nxt[i] = a
    return nxt


def test_fork_replays_identically():
    sim = make_sim(n=8, p_delay=0.2, seed=3)
    rng = np.random.default_rng(0)
    for _ in range(20):
        sim.step(random_legal_actions(sim, rng))
    twin = sim.fork()
    for _ in range(50):
        a = random_legal_actions(sim, rng)
        s1, i1 = sim.step(a)
        s2, i2 = twin.step(a)
        assert i1 == i2
    for name in ("pos", "goal", "phase", "delay_remaining", "tasks_done", "last_progress_tick"):
        np.testing.assert_array_equal(getattr(s1, name), getattr(s2, name))
    assert s1 is not s2 and s1.pos is not s2.pos


def test_reset_is_deterministic():
    a, b = make_sim(n=5, seed=9).state, make_sim(n=5, seed=9).state
    np.testing.assert_array_equal(a.pos, b.pos)
    np.testing.assert_array_equal(a.goal, b.goal)
    assert len(set(a.goal.tolist())) == 5


def test_actions_to_arrows():
    g = Grid.from_file(ROOM)
    pos = np.array([12, 12, 12, 12, 12])
    act = np.array([7, 17, 11, 13, 12])
    assert actions_to_arrows(g, pos, act) == "↑↓←→·"
    with pytest.raises(ValueError):
        actions_to_arrows(g, np.array([4]), np.array([5]))  # row wrap is not a move
