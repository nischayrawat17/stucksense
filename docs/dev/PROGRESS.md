# Progress and decision log

Living state of the project. Updated at the end of every milestone (see CLAUDE.md → Context handoff).

## Status

| Milestone | Status | Version | Notes |
|---|---|---|---|
| M0 Setup | ✅ done | — | uv, ruff, pytest, CI green |
| M1 Engine | ⏳ next | v0.1.0 | brief: docs/dev/milestones/M1.md |
| M2 Jams and features | ⬜ | v0.2.0 | |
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

## Public API (what exists)

- `stucksense` package skeleton only (M0).

## Deviations from DESIGN.md

- None yet.

## Known issues

- Local shell sources ROS 2 Humble → run tools with `env -u PYTHONPATH`. CI is unaffected.

## Performance

- Not measured yet.

## Later (ideas parked outside current scope)

- Numba for the PIBT inner loop if profiling shows it is needed.
- LoRR Start-Kit cross-check (M5).
