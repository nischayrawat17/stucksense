# StuckSense: Design Document

> A warehouse robot fleet that forecasts jams before they happen, fixes the smallest thing that prevents them, and comes with a calibrated guarantee on how many jams it misses.

This file is the single source of truth for the project: what we are building, the exact definitions, how the repo is laid out, and the rules we follow. If the code and this file disagree, fix one of them in the same commit.

- **Status:** design, v0 (Jan 2027)
- **Scope of v1:** simulation only. The real-robot stage (ESP32 tabletop fleet) is deferred and listed at the end.

---

## 1. The research question

**Question.** Can a learned jam forecaster with a calibrated missed-jam rate, triggering the cheapest sufficient intervention, reduce jams in a lifelong warehouse fleet under random delays, beyond what simpler explanations give?

The simpler explanations are: throttling how many robots move, and randomly timed fixes.

**Hypotheses (each one is falsifiable)**

| ID | Hypothesis | Experiment |
|---|---|---|
| H1 | Flow-Free-derived bottleneck features (gate load, stranded robots, dead-end pockets) improve jam forecasting over position-only inputs | E1 |
| H2 | Conformal calibration keeps the missed-jam rate at or below α on unseen maps and seeds | E3 |
| H3 | At a matched intervention rate, forecaster-triggered fixes cut jam time more than a tuned robot cap or shuffled alarm times | E2 |

**What would count as failure:** H1 or H3 not holding is still a publishable, honest result. Report it.

---

## 2. Definitions (exact, so code and paper match)

| Term | Definition |
|---|---|
| **Map** | 4-connected grid; cells are free or blocked. Loaded from MovingAI `.map` files. |
| **Tick** | One simulation step. Every robot either moves one cell or waits. An action is the robot's next cell; its current cell means wait. |
| **Robot state** | Position, current task (pickup cell, then drop-off cell), and remaining delay ticks. |
| **Task** | Lifelong: a robot that finishes a drop-off immediately receives a new random pickup/drop-off pair. No two robots share a current goal; a goal may be another robot's current cell. Goals are drawn from the largest connected free region. |
| **Conflict** | Two robots in the same cell at the same tick (vertex), or swapping cells in one tick (edge). Both are forbidden. |
| **Delay** | At each tick, a robot that is not already delayed starts a delay with probability `p_delay`; the duration is uniform on `[delay_min, delay_max]` ticks (default 1–10), during which it cannot move. The draw is a hash of `(seed, robot_id, tick)`, so forked runs see identical delays. |
| **Progress** | A robot makes progress at a tick if its shortest-path distance to its current goal decreases. |
| **Stuck robot** | A robot with an unfinished task that has made no progress for `T_stuck` consecutive ticks (default 10). |
| **Zone** | A fixed square tile of the map, `Z × Z` cells (default 8). |
| **Jam** | A zone containing at least `N_jam` stuck robots at the same tick (default 3). The jam starts at the first such tick and ends when the count drops below `N_jam`. |
| **Jam time** | Sum over jams of (duration in ticks × robots stuck in it). Reported per 1,000 robot-ticks. |
| **Forecast target** | `y(t, z) = 1` if a jam starts in zone `z` within `(t, t + k]` (default `k = 20` ticks). |
| **Risk score** | `s(t, z)` in [0, 1], the forecaster's output. |
| **Alarm** | Raised for zone `z` when `s(t, z) ≥ τ`. |
| **Missed-jam rate** | Fraction of real jam starts that had no alarm in their zone during the `k` ticks before they began. |
| **Shadow run** | A fork of the simulator at tick `t` with interventions disabled (same seed, same delays). Used only to label what would have happened. |
| **Intervention** | One rung of the fix ladder (Section 5), applied to robots in or near an alarmed zone. |

### Flow-Free-derived features (the novel part)

| Feature | Formula / rule | Flow Free origin |
|---|---|---|
| **Gate** | A cell or short run of cells whose removal splits the free space (articulation points and narrow cuts of width 1 or 2) | Narrow gates between regions |
| **Gate load** | (robots whose next `h` planned steps cross the gate) ÷ (gate width) | Pipes through a gate ≤ gate width |
| **Stranded robot** | A robot whose goal is unreachable through currently free cells, with other robots treated as blocked | Stranded region (D2) |
| **Dead-end pocket** | A region joined to the rest by a width-1 gate, with a robot inside and another robot about to enter | Pocket and gate rule (D4) |
| **Wait-graph cycle** | A cycle in the graph where robot A waits on robot B (classic deadlock check; baseline, not ours) | — |

Flow Free rules that do **not** transfer (say so in the paper): checkerboard parity and "fill every cell", because robots do not have to cover the map, and self-touch.

---

## 3. System architecture

```
        ┌──────────────┐  state  ┌──────────────┐ features ┌─────────────┐ scores ┌──────────────┐
  map ─▶│  Simulator   │────────▶│  Features    │─────────▶│ Forecaster  │───────▶│ Calibrated   │
 seed ─▶│ (env + PIBT) │         │ (gates, etc.)│          │ (tiny CNN)  │        │ alarm  s≥τ   │
        └──────▲───────┘         └──────────────┘          └─────────────┘        └──────┬───────┘
               │                                                                          │ alarm
               │              ┌────────────────────────────┐                              │
               └──────────────│ Fix ladder: pause → local  │◀─────────────────────────────┘
                   actions    │ replan → full replan       │
                              └────────────────────────────┘
   Offline: Simulator ──fork()──▶ shadow runs ──▶ labels ──▶ train forecaster / calibrate τ
```

**Module contracts**

- `Sim(cfg)`, `Sim.reset() -> State`, `Sim.step(actions) -> State, info`, `Sim.fork() -> Sim`, with a gym-like interface in the style of POGEMA.
- `Planner.plan(state) -> actions`. PIBT first; other planners implement the same interface. PIBT priority = ticks since the current goal was assigned, ties by lower id; a pushed robot breaks distance ties by stepping off the pusher's path.
- `features(state, plan) -> np.ndarray[C, H, W]`: stacked grids the network reads.
- `Forecaster(x) -> risk[Hz, Wz]`: one score per zone.
- `Trigger.decide(state, risk) -> list[Intervention]`. Every baseline is a Trigger.
- `Ladder.apply(state, intervention) -> actions override`.

---

## 4. Milestones

| M | Build | Done when |
|---|---|---|
| **M0 Setup** | Repo, uv, ruff, pytest, CI badge | `pytest` passes locally and on GitHub |
| **M1 Engine** | Map loader, fleet state, lifelong tasks, delays, PIBT, `fork()`, renderer | 10,000 ticks with 100 robots and zero conflicts; a forked run replays identically |
| **M2 Jams and features** | Jam labeler, gate finder, gate load, stranded, pockets, wait-graph | Unit tests on tiny hand-made maps (1-wide corridor, dead-end pocket) pass; a jam shows up in the renderer |
| **M3 Forecaster** | Dataset generator (rollouts + shadow labels), tiny CNN, training loop | PR curve and lead-time plot; feature ablation (H1) done |
| **M4 Calibration** | Split conformal threshold for a target α | Empirical missed-jam rate ≤ α on held-out maps and seeds (H2) |
| **M5 Closed loop** | Fix ladder + all triggers + evaluation runner | Main results table and intervention-rate curves (H3), 30+ seeds with 95% confidence intervals |
| **M6 Write-up** | README results, figures, sim video, `docs/math`, paper draft | Every figure is rebuilt by one command; paper draft complete |

Each milestone gets a GitHub milestone, a branch, and a tag when done (`v0.1` after M1, and so on).

---

## 5. Fix ladder

Apply the cheapest rung first. After each rung, recompute the risk; escalate only if it is still above τ.

1. **Pause**: hold 1–3 robots that are heading into the gate for `P` ticks (default 5). Choose the robots with the least progress urgency.
2. **Local replan**: replan only the robots within radius `r` of the zone (windowed PIBT with a different priority order).
3. **Full replan**: replan every robot.

Log every intervention along with its cost (robot-ticks paused, number of robots replanned).

---

## 6. Experiments

**Maps.** MovingAI `warehouse-10-20-10-2-1` and `warehouse-20-40-10-2-1`, plus `random-32-32-20` and a `room` map as unseen layouts. Fleet sizes: 50, 100, 200, 400. `p_delay` in {0.01, 0.03, 0.05}.

**Baselines (triggers)**

| Trigger | What it does |
|---|---|
| `none` | Never intervene |
| `always` | Full replan every tick |
| `fixed_interval` | Full replan every `n` ticks |
| `wait_time` | Alarm when any robot has waited more than `w` ticks |
| `wait_cycle` | Alarm when the wait graph has a cycle |
| `robot_cap` | Tuned limit on the number of robots moving at once |
| `shuffled` | The forecaster's own alarm count, at random times in the same episode |
| `oracle` | Perfect foresight from shadow runs (upper bound) |
| `stucksense` | Calibrated forecaster + fix ladder |

**Experiment list**

- **E1, forecasting (H1):** precision-recall and lead-time curves; inputs with vs without Flow Free features.
- **E2, closed loop (H3):** jam time and throughput vs intervention rate, for each trigger.
- **E3, calibration (H2):** empirical missed-jam rate vs target α ∈ {0.05, 0.1, 0.2}.
- **E4, generalization:** train on warehouse maps, test on unseen layouts and larger fleets.

**Metrics:** throughput (tasks completed per 1,000 ticks), jam time per 1,000 robot-ticks, missed-jam rate, false-alarm rate, intervention cost, and wall-clock time per tick.

**Statistics:** 30+ seeds, with paired seeds across triggers. Report means with 95% bootstrap confidence intervals. No cherry-picked seeds.

---

## 7. Repo layout

```
stucksense/
├── README.md                 # pitch, demo GIF, headline result, quick start
├── DESIGN.md                 # this file
├── LICENSE                   # MIT
├── pyproject.toml            # dependencies + tool settings (uv)
├── uv.lock
├── .github/workflows/ci.yml  # ruff + pytest on every push
├── configs/                  # one YAML per experiment; nothing hard-coded
│   ├── sim_debug.yaml
│   ├── dataset.yaml
│   ├── train_forecaster.yaml
│   └── eval_main.yaml
├── maps/                     # MovingAI .map files + README stating the source
├── src/stucksense/
│   ├── config.py             # dataclass configs loaded from YAML
│   ├── env/
│   │   ├── grid.py           # map loading, neighbors, distance tables
│   │   ├── tasks.py          # lifelong task generator
│   │   ├── delays.py         # keyed delay model
│   │   └── sim.py            # Sim: reset / step / fork
│   ├── planners/
│   │   ├── base.py           # Planner interface
│   │   └── pibt.py           # PIBT, written from the paper
│   ├── jams/
│   │   ├── label.py          # ground-truth jam detection
│   │   ├── gates.py          # articulation points, narrow cuts
│   │   └── features.py       # gate load, stranded, pockets, wait-graph
│   ├── forecast/
│   │   ├── dataset.py        # rollouts + shadow labels -> tensors
│   │   ├── model.py          # tiny CNN (< 5M params)
│   │   └── train.py
│   ├── calibrate/
│   │   └── conformal.py      # split conformal threshold for alpha
│   ├── intervene/
│   │   ├── ladder.py         # pause -> local -> full
│   │   └── triggers.py       # every baseline + stucksense
│   ├── eval/
│   │   ├── metrics.py
│   │   └── runner.py         # runs a config over seeds, writes CSV
│   └── viz/
│       └── render.py         # frames -> MP4/GIF
├── scripts/                  # thin command-line entry points; logic lives in src/
│   ├── simulate.py
│   ├── make_dataset.py
│   ├── train.py
│   ├── calibrate.py
│   ├── evaluate.py
│   └── make_figures.py
├── tests/                    # pytest; tiny maps, deterministic seeds
├── docs/math/                # one write-up per idea, written by me
│   ├── 01_jams.md
│   ├── 02_gate_load.md
│   ├── 03_forecaster.md
│   ├── 04_conformal.md
│   └── 05_fix_ladder.md
├── notebooks/                # exploration only; never the source of a result
├── results/                  # small CSVs + figures that are committed
└── assets/                   # README GIF / video
```

**Ideas taken from well-known repos**

- [nanoGPT](https://github.com/karpathy/nanoGPT): small, readable code that you can understand top to bottom; settings in config files; a README led by results.
- [CleanRL](https://github.com/vwxyzjn/cleanrl): every detail of a method is readable in one place (each trigger stays short and self-contained); seeded runs; TensorBoard tracking; published benchmark numbers.
- [POGEMA](https://github.com/Cognitive-AI-Systems/pogema): gym-like `reset`/`step` and one config object controlling the environment.
- [LoRR Start-Kit](https://github.com/MAPF-Competition/Start-Kit): the planner kept separate from the simulator; standard problem files; a separate visualizer.
- [alpha-zero-general](https://github.com/suragnair/alpha-zero-general): environment logic kept separate from learning and search.

---

## 8. Tech stack

| Need | Choice | Why |
|---|---|---|
| Language | Python 3.12 | Fast to write; the ML ecosystem |
| Environment / packages | uv | One lockfile; reproducible installs |
| Arrays | NumPy (add Numba only if profiling says so) | Keep it simple first |
| Learning | PyTorch (CUDA on the RTX 4060) | Standard |
| Graph algorithms | My own BFS / articulation-point code (networkx only in tests as a cross-check) | I understand every line |
| Plots / video | matplotlib + ffmpeg | No GUI dependency |
| Tracking | TensorBoard | Free, local |
| Quality | ruff (lint + format), pytest, GitHub Actions | Green badge; catches regressions |

**Deliberately not in v1:** C++, ROS 2, Isaac Sim, Hydra. Add them only if a milestone needs them.

---

## 9. Rules I follow

1. **I write the core logic myself**: PIBT, jam labeling, features, conformal. AI help goes to explanations and reviews, not to generating those parts.
2. **Every result comes from a script + a config + a seed.** `results/README.md` lists the command that made each figure.
3. **Tests before trust:** each feature gets a tiny hand-made map where I know the right answer.
4. **Commits:** small, with Conventional Commit prefixes (`feat:`, `fix:`, `test:`, `docs:`, `exp:`, `refactor:`). One milestone = one branch, merged by pull request.
5. **No secret knobs:** every parameter lives in `configs/` and in Section 2 of this file.
6. **Honest reporting:** negative results go in the README and paper.
7. **Big files stay out of git:** datasets, checkpoints and raw runs go to `data/` and `runs/` (both gitignored).

---

## 10. Open decisions (decide before the milestone that needs them)

- [ ] Fixed zones vs sliding windows (M2)
- [ ] Gate definition on gridded warehouses: warehouse-10-20 has no articulation points, so narrow corridors must count (M2)
- [ ] `T_stuck`, `N_jam`, `k`, `Z` defaults: tune on a pilot run, then freeze and record them here (M2)
- [ ] Forecaster architecture: small CNN vs a GNN over gate nodes (M3)
- [x] Rotation actions (as in LoRR) or not (M1): **no**
- [ ] Whether to validate on the LoRR Start-Kit as a second simulator (M5)
- [ ] Advisor: which VT robotics professor to email (by M3)

## 11. Deferred: Stage 7, real robots

Four ESP32 robots plus a webcam with ArUco markers, mixed with virtual robots. Monitor-only sessions test whether the calibrated missed-jam rate holds on real delays, with propensity-weighted calibration when alarms act. Revisit after M5.

## 12. Key references

- Okumura et al., *Priority Inheritance with Backtracking for Iterative Multi-agent Path Finding* (PIBT), AIJ 2022.
- Stern et al., *Multi-Agent Pathfinding: Definitions, Variants, and Benchmarks*, SoCS 2019 (MovingAI maps).
- Jiang et al., *Scaling Lifelong MAPF to More Realistic Settings*, SoCS 2024 (names congestion prediction as open).
- Yu & Wolf, *Congestion Prediction for Large Fleets of Mobile Robots*, ICRA 2023.
- Zahrádka et al., *Should I Replan? Learning to Spot the Right Time in Robust MAPF Execution*, arXiv 2604.25567, 2026.
- Angelopoulos & Bates, *A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification*, 2021.
- Li et al., *Pairwise Symmetry Reasoning for Multi-Agent Path Finding Search*, AIJ 2021 (corridor reasoning).
