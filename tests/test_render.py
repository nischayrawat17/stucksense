import subprocess
import sys

from stucksense.config import SimConfig
from stucksense.env.sim import Sim
from stucksense.eval.runner import rollout
from stucksense.planners.pibt import PIBT
from stucksense.viz.render import render


def test_render_gif(tmp_path):
    sim = Sim(SimConfig(map_path="maps/test/room5.map", n_robots=4, p_delay=0.3))
    sim.reset()
    res = rollout(sim, PIBT(sim.grid), ticks=3, record_every=1)
    assert len(res.frames) == 4
    out = tmp_path / "x.gif"
    render(sim.grid, res.frames, out)
    assert out.stat().st_size > 0


def test_simulate_script(tmp_path):
    cfg = tmp_path / "c.yaml"
    cfg.write_text("map_path: maps/test/room5.map\nn_robots: 5\nmax_ticks: 20\n")
    out = subprocess.run(
        [sys.executable, "scripts/simulate.py", "--config", str(cfg)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert "ms/tick" in out
