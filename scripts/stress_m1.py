"""M1 stress tests: fleet-size sweep, delay sweep, 10-seed kill test. Prints Markdown.

uv run python scripts/stress_m1.py --config configs/sim_debug.yaml --ticks 2000
"""

import argparse
import dataclasses

from stucksense.config import load_config
from stucksense.env.sim import Sim
from stucksense.eval.runner import rollout
from stucksense.planners.pibt import PIBT


def run(cfg, ticks):
    sim = Sim(cfg)
    sim.reset()
    return rollout(sim, PIBT(sim.grid), ticks)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", required=True)
    ap.add_argument("--ticks", type=int, default=2000)
    args = ap.parse_args()
    base = load_config(args.config)
    rep = dataclasses.replace

    print(f"### Fleet size (p_delay={base.p_delay}, {args.ticks} ticks, seed {base.seed})\n")
    print("| robots | ms/tick | tasks / 1000 ticks |\n|---|---|---|")
    for n in (50, 100, 200, 400):
        r = run(rep(base, n_robots=n), args.ticks)
        print(f"| {n} | {r.ms_per_tick:.2f} | {r.throughput:.1f} |")

    print(f"\n### Delay sweep ({base.n_robots} robots)\n")
    print("| p_delay | tasks / 1000 ticks |\n|---|---|")
    for p in (0.0, 0.01, 0.05):
        print(f"| {p} | {run(rep(base, p_delay=p), args.ticks).throughput:.1f} |")

    print(f"\n### Kill test (10 seeds, {base.n_robots} robots)\n")
    print("| seed | tasks / 1000 ticks |\n|---|---|")
    for seed in range(10):  # Sim.step raises on any conflict, so finishing == no conflicts
        print(f"| {seed} | {run(rep(base, seed=seed), args.ticks).throughput:.1f} |")


if __name__ == "__main__":
    main()
