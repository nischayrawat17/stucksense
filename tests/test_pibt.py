import numpy as np
import pytest

from stucksense.config import SimConfig
from stucksense.env.sim import Sim
from stucksense.planners.pibt import PIBT


def run(sim, ticks):
    planner = PIBT(sim.grid)
    done = 0
    for _ in range(ticks):
        _, info = sim.step(planner.plan(sim.state))  # step raises on any conflict
        done += info["tasks_completed"]
    return done


def test_room_20_robots_no_conflicts():
    sim = Sim(SimConfig(map_path="maps/test/room5.map", n_robots=20, seed=0, p_delay=0.02))
    sim.reset()
    assert run(sim, 1000) > 0


@pytest.mark.parametrize("name,row", [("up", 1), ("down", 0)])
def test_corridor_pocket_swap(name, row):
    """Two robots swap ends of a 1-wide corridor using the side pocket at column 4.

    Plain PIBT is incomplete on non-biconnected maps: whichever robot is pushed must step
    into the pocket, or it is shoved to the dead end and both wait forever. The pushed
    robot's tie-break (step off the pusher's path) makes it take the pocket whichever
    side the pocket is on.
    """
    sim = Sim(SimConfig(map_path=f"maps/test/corridor_pocket_{name}.map", n_robots=2))
    sim.reset()
    left, right = sim.grid.index(row, 0), sim.grid.index(row, 6)
    sim.state.pos = np.array([left, right])
    sim.state.goal = np.array([right, left])
    sim.state.goal_tick[:] = 0
    planner = PIBT(sim.grid)
    reached = [False, False]
    for _ in range(20):
        sim.step(planner.plan(sim.state))
        reached[0] |= bool(sim.state.pos[0] == right)
        reached[1] |= bool(sim.state.pos[1] == left)
        if all(reached):
            break
    assert all(reached)


def test_delayed_robot_pinned():
    sim = Sim(SimConfig(map_path="maps/test/room5.map", n_robots=3))
    sim.reset()
    sim.state.delay_remaining[:] = [5, 0, 0]
    actions = PIBT(sim.grid).plan(sim.state)
    assert actions[0] == sim.state.pos[0]


def test_deterministic():
    a = Sim(SimConfig(map_path="maps/test/room5.map", n_robots=10, seed=4, p_delay=0.05))
    a.reset()
    b = a.fork()
    assert run(a, 200) == run(b, 200)
    np.testing.assert_array_equal(a.state.pos, b.state.pos)


@pytest.mark.slow
def test_warehouse_100_robots_10k_ticks():
    cfg = SimConfig(map_path="maps/warehouse-10-20-10-2-1.map", n_robots=100, seed=0, p_delay=0.01)
    sim = Sim(cfg)
    sim.reset()
    assert run(sim, 10_000) > 0
