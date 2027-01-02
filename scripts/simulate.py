"""Run one PIBT episode and optionally render it.

    uv run python scripts/simulate.py --config configs/sim_debug.yaml --ticks 500 \
        --out runs/debug.gif
"""

import argparse
import dataclasses

from stucksense.config import load_config
from stucksense.env.sim import Sim
from stucksense.eval.runner import rollout
from stucksense.planners.pibt import PIBT
from stucksense.viz.render import render


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", required=True)
    ap.add_argument("--ticks", type=int, help="default: config max_ticks")
    ap.add_argument("--out", help=".gif or .mp4 path; omit to skip rendering")
    ap.add_argument("--every", type=int, default=1, help="record every Nth tick")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--n-robots", type=int)
    args = ap.parse_args()

    cfg = load_config(args.config)
    overrides = {"seed": args.seed, "n_robots": args.n_robots}
    cfg = dataclasses.replace(cfg, **{k: v for k, v in overrides.items() if v is not None})
    sim = Sim(cfg)
    sim.reset()
    res = rollout(sim, PIBT(sim.grid), args.ticks or cfg.max_ticks, args.every if args.out else 0)
    print(
        f"{res.n_robots} robots, {res.ticks} ticks: {res.tasks_completed} tasks, "
        f"throughput {res.throughput:.1f}/1000 ticks, {res.ms_per_tick:.2f} ms/tick"
    )
    if args.out:
        render(sim.grid, res.frames, args.out)
        print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
