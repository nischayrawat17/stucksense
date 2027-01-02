![CI](https://github.com/nischayrawat17/stucksense/actions/workflows/ci.yml/badge.svg)
# stucksense
Calibrated jam forecasting for warehouse robot fleets

![100 PIBT robots on warehouse-10-20-10-2-1](assets/m1_demo.gif)

*M1: 100 robots running lifelong pickup/drop-off tasks with PIBT and random delays (black outline = delayed).*

## Quick start

```bash
uv sync
uv run pytest -m "not slow"
uv run python scripts/simulate.py --config configs/sim_debug.yaml --ticks 500 --out runs/debug.gif
```
