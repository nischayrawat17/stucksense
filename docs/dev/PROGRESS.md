# Progress and decision log

Living state of the project. Updated at the end of every milestone (see CLAUDE.md → Context handoff).

## Status

| Milestone | Status | Version | Notes |
|---|---|---|---|
| M0 Setup | ✅ done | — | uv, ruff, pytest, CI green |
| M1 Engine | ✅ done (PR open) | v0.1.0 | sim + PIBT + renderer; 5.7 ms/tick @400 robots |
| M2 Jams and features | ⏳ next | v0.2.0 | brief: docs/dev/milestones/M2.md |
| M3 Forecaster | ⬜ | v0.3.0 | |
| M4 Calibration | ⬜ | v0.4.0 | |
| M5 Closed loop | ⬜ | v0.5.0 | |
| M6 Write-up | ⬜ | v1.0.0 | |
| Stage 7 Real robots | ⏸ deferred | — | revisit after M5 |

## Decision log

| Date | Decision | Why |
|---|---|---|
| 2027-01-01 | Own Python simulator, not the LoRR C++ Start-Kit | Understand every line; the Start-Kit is an optional cross-check at M5 |
| 2027-01-01 | 4-connected moves, no rotation | Simpler engine; revisit if comparing to LoRR |
| 2027-01-01 | Stage 7 (hardware) deferred | Focus v1 on the simulation research claim |
| 2027-01-02 | Context lives on `main` (CLAUDE.md + docs/dev), not on a separate branch | Every milestone branch sees it; history stays linear and reviewable |
| 2027-01-02 | Delay duration uniform on [1, 10] ticks; a delay can only start while the robot is not already delayed | Simple, bounded, easy to explain |
| 2027-01-02 | PIBT priority = ticks since the current goal was assigned (reset at pickup *and* drop-off), ties by lower id | Paper's rule; the reset gives the reachability guarantee; id tie-break keeps it deterministic |
| 2027-01-02 | A goal may be another robot's current cell; only current goals must be distinct | Keeps task draws independent of sim state; PIBT pushes robots off cells |
| 2027-01-02 | Actions are next-cell flat indices (current cell = wait); `actions_to_arrows` prints ↑↓←→· for debugging | PIBT outputs cells; `step` checks adjacency directly |
| 2027-01-02 | Delays hashed with SplitMix64 on (seed, robot_id, tick) instead of `default_rng([seed, id, tick])` | default_rng costs 106 µs/robot (42 ms/tick at 400 robots); the hash is vectorized, <1 µs, same keyed determinism |
| 2027-01-02 | Goals keyed by (seed, robot_id, k-th goal) via `default_rng`; rejection keeps goals distinct | Robot i's k-th goal doesn't depend on others' timing, so shadow runs diverge less; rare event, speed irrelevant |
| 2027-01-02 | PIBT tie-break: a pushed robot prefers, among equally good cells, the one farthest from the pusher's goal; then lower cell index | Without it the corridor-pocket swap deadlocks when the pocket is below the corridor (tested) |
| 2027-01-02 | Robots and goals live only in the largest connected free region | Every goal is reachable; random maps can have isolated cells |
| 2027-01-02 | Nischay asked Claude to write the core bodies (BFS, PIBT) and the 00_pibt.md draft this milestone | His call at M1 start; he reviews via the overall-logic summary |

## Public API (what exists)

- `config.SimConfig`, `load_config(path)`: frozen dataclass from YAML; unknown keys raise.
- `env.grid.Grid`: `from_file(path)`, `free`, `neighbors[v]`, `index(r, c)`, `coords(v)`, `dist(goal)` (cached BFS, sentinel `unreachable`), `largest_component()`.
- `env.delays`: `keyed_uniform(seed, ids, tick, stream)`, `draw_delays(seed, ids, tick, p, dmin, dmax)` → durations (0 = none).
- `env.tasks`: `draw_goal(seed, robot_id, k, cells, taken)`, `draw_starts(seed, n, cells)`.
- `env.sim`: `State` (tick, pos, goal, phase, goals_given, goal_tick, delay_remaining, last_progress_tick, tasks_done; `.copy()`), `Sim(cfg, grid=None)` with `reset()`, `step(actions) -> (state, info)`, `fork()`; `ConflictError`; `actions_to_arrows(grid, pos, actions)`.
- `planners.base.Planner.plan(state)`; `planners.pibt.PIBT(grid)`.
- `eval.runner.rollout(sim, planner, ticks, record_every=0) -> RolloutResult` (throughput, ms_per_tick, frames).
- `viz.render.render(grid, frames, out, fps, dpi)`: GIF (Pillow) or MP4 (ffmpeg).
- Scripts: `scripts/simulate.py`, `scripts/stress_m1.py`.

## Deviations from DESIGN.md

- `Sim.reset()` takes no config; the config is given to `Sim(cfg)` once (POGEMA-style). DESIGN §3 updated.
- `Sim.step` mutates and returns the same `State` object; use `state.copy()` / `sim.fork()` to keep snapshots.
- Delay RNG is a SplitMix64 hash, not `np.random.default_rng` (see decision log). Still keyed by (seed, robot_id, tick).

## Known issues

- Local shell sources ROS 2 Humble → run tools with `env -u PYTHONPATH`. CI is unaffected.
- `Grid.dist` cache is unbounded: one int32 table per goal cell (40 KB on warehouse-10-20), up to ~230 MB after a long run that touches every cell. Bound it or use uint16 if larger maps need it.
- PIBT recursion depth can reach the fleet size; Python's default limit (1000) is fine up to ~1000 robots.
- Final cell-index tie-break slightly biases robots toward up/left in exact ties. The paper uses random tie-breaks; revisit if livelock or odd drift shows up.
- PIBT remains incomplete on non-biconnected maps (dead ends can deadlock). That is expected and is a jam source, not a bug.
- `.gitignore`'s `env/` rule used to hide `src/stucksense/env/`; fixed by anchoring it to the repo root.

## Performance

Measured 2027-01-02 on the dev machine (WSL2, single thread), warehouse-10-20-10-2-1, 2,000 ticks, seed 0, `scripts/stress_m1.py --config configs/sim_debug.yaml`.

| robots | ms/tick | tasks / 1000 ticks |
|---|---|---|
| 50 | 1.27 | 263.5 |
| 100 | 2.24 | 504.0 |
| 200 | 3.71 | 880.5 |
| 400 | 5.73 | 1418.5 |

Target < 50 ms/tick at 200 robots: met (3.7 ms).

Delay sweep, 100 robots: p_delay 0 → 541.5, 0.01 → 504.0, 0.05 → 377.0 tasks/1000 ticks (drops as expected).

Kill test, 10 seeds × 100 robots × 2,000 ticks: all finished with zero conflicts; throughput 478.5–504.0.

Slow test (100 robots × 10,000 ticks): 14.5 s, zero conflicts.

GIF check: robots queue single-file in the 1-wide shelf aisles, mostly behind delayed robots. At 100 robots and p=0.01 the fleet still scales (throughput roughly linear up to 400), so clear jams will need denser fleets and higher p_delay.

## Later (ideas parked outside current scope)

- Numba for the PIBT inner loop if profiling shows it is needed.
- LoRR Start-Kit cross-check (M5).
