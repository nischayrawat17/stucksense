# Maps

| File | Source |
|---|---|
| `warehouse-10-20-10-2-1.map` | MovingAI MAPF benchmarks, https://movingai.com/benchmarks/mapf/index.html |
| `random-32-32-20.map` | MovingAI MAPF benchmarks, same source |
| `test/*.map` | Hand-made for unit tests (this repo, MIT) |

The MovingAI maps come from Stern et al., *Multi-Agent Pathfinding: Definitions, Variants,
and Benchmarks*, SoCS 2019. They are distributed freely for research; please cite that paper
when using them.

Format: header lines `type`, `height`, `width`, `map`, then `height` rows of `width` chars.
Free cells are `.`, `G`, `S`; everything else (`@`, `T`, `O`, `W`) is blocked.

Test maps:
- `room5.map`: 5x5, all free.
- `corridor_pocket_{up,down}.map`: 1-wide corridor of 7 cells with a 1-cell side pocket above
  (or below) column 4. Used for the PIBT swap test.
- `tiny.map`: 3x4 mixing all free/blocked symbols, for parser tests.
