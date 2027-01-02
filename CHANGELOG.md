# Changelog

All notable changes to this project are documented here.
Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow [Semantic Versioning](https://semver.org/) (one minor version per milestone).

## [Unreleased]

## [0.1.0] - M1 Engine

### Added
- `SimConfig` + `configs/sim_debug.yaml`; pyyaml and matplotlib dependencies.
- MovingAI maps `warehouse-10-20-10-2-1` and `random-32-32-20`, plus hand-made test maps.
- `Grid`: MovingAI loader, 4-neighbors, cached BFS distance tables, largest component.
- Keyed delay model (SplitMix64 on seed, robot, tick) and keyed lifelong task generator.
- `Sim` with `reset` / `step` / `fork`, conflict checks, and an `actions_to_arrows` debug helper.
- PIBT planner with a step-aside tie-break for pushed robots.
- Rollout runner, GIF/MP4 renderer, `scripts/simulate.py`, `scripts/stress_m1.py`, demo GIF.
- `docs/math/00_pibt.md`.

### Fixed
- `.gitignore` no longer hides `src/stucksense/env/`.

## [0.0.0] - M0 Setup

### Added
- Project design (DESIGN.md), Claude Code context system (CLAUDE.md, docs/dev/), milestone skills, PR template.

## [0.0.0] - 2027-01-02

### Added
- M0 scaffold: uv project, ruff, pytest, GitHub Actions CI.
