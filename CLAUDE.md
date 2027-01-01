# StuckSense: instructions for Claude Code

StuckSense is a research-grade portfolio project by Nischay Rawat (Virginia Tech, Mechanical Engineering). It builds a lifelong warehouse multi-robot simulator, then a learned jam forecaster with Flow-Free-derived bottleneck features, then a conformal-calibrated alarm that triggers a "cheapest fix first" intervention ladder.

The full spec is in DESIGN.md (imported below). Current state and decisions are in docs/dev/PROGRESS.md (imported below). Read both before doing anything.

@DESIGN.md
@docs/dev/PROGRESS.md

## How we work

- **One milestone = one Claude Code session = one branch = one pull request.** Milestones M1–M6 are defined in DESIGN.md §4. Each has a brief in `docs/dev/milestones/M<n>.md`.
- Start a milestone with `/start-milestone <n>`. Finish it with `/finish-milestone <n>`.
- Nischay is the engineer; you are the pair programmer. He tests, reviews and decides. Never merge, tag or push to `main` yourself unless he says so in this session.

## Who writes what (learning mode)

Nischay must be able to explain every line in an interview, and admissions reviewers will test this. So:

- **You write:** scaffolding, configs, CLI scripts, plotting/rendering, test harnesses, CI, and docs structure.
- **Core algorithms are guided, not handed over.** This covers the PIBT planner, jam labeling, gate/feature computation, conformal calibration and the fix ladder. For these:
    1. Explain the algorithm in plain language first, with a small worked example or ASCII diagram.
    2. Write the function signature, docstring and tests.
    3. Let Nischay write the body. Give hints when he is stuck; review his code line by line.
    4. Write the body yourself only if he explicitly says "write it". Even then, walk through it line by line afterwards.
- Explain before code, always. Keep explanations concise.
- When debugging, change one thing at a time and say what you expect to happen.

## Commands (run from the repo root)

- Nischay's shell sources ROS 2 Humble, which pollutes `PYTHONPATH` and breaks pytest. **Always prefix with `env -u PYTHONPATH`.**
- Install / sync: `env -u PYTHONPATH uv sync`
- Tests: `env -u PYTHONPATH uv run pytest`
- Fast tests only: `env -u PYTHONPATH uv run pytest -m "not slow"`
- Lint + format: `env -u PYTHONPATH uv run ruff format . && env -u PYTHONPATH uv run ruff check .`
- Add a dependency: `uv add <pkg>` (dev-only: `uv add --dev <pkg>`). Record why in PROGRESS.md.
- The environment is WSL2 Ubuntu 22.04 with an RTX 4060 (8 GB) and Python 3.12 via uv. PyTorch is not installed until M3.

## Code standards

- `src/` layout. Logic lives in `src/stucksense/`; `scripts/` are thin CLI wrappers.
- Type hints on public functions. NumPy-style docstrings that state units (ticks, cells).
- No magic numbers: every parameter lives in a dataclass config loaded from `configs/*.yaml`, and matches the definitions in DESIGN.md §2.
- Determinism: every random draw comes from a seeded `np.random.Generator`. Delays are keyed by `(seed, robot_id, tick)`.
- Tests use tiny hand-made maps where the right answer is known. Mark long tests `@pytest.mark.slow`.
- Keep functions small and readable, in the spirit of nanoGPT and CleanRL. Don't add an abstraction until it has two users.

## Git conventions

- Branch names: `m<n>-<short-name>` (e.g. `m1-engine`); small fixes go in `fix/<topic>`.
- Conventional Commits: `feat:`, `fix:`, `test:`, `docs:`, `refactor:`, `perf:`, `exp:`, `chore:`. One logical change per commit, and commit often.
- Never commit `data/`, `runs/`, checkpoints or large videos. Only small GIFs (under 5 MB) go in `assets/`.
- Each PR uses `.github/pull_request_template.md`. CI must be green before merge.
- After merge, Nischay tags the release: M1 → `v0.1.0`, M2 → `v0.2.0`, and so on.

## Context handoff (mandatory at the end of every milestone)

The next session starts with no memory of this one. Before the milestone PR is opened, update these files in the same branch:

1. `docs/dev/PROGRESS.md`: mark the milestone done; add decisions made (with reasons), deviations from DESIGN.md, the public API that now exists (module → key functions/classes, one line each), known issues, and measured performance numbers.
2. `docs/dev/milestones/M<n+1>.md`: rewrite the next brief as a new context layer. Include what now exists and how to use it, the interfaces the next milestone must build on, gotchas found, open decisions it must settle, exact tests and stress tests, and "done when".
3. `DESIGN.md`: if a definition or default changed, update it and note it in PROGRESS.md.
4. `CHANGELOG.md`: add an entry under the new version.

Keep CLAUDE.md itself under 200 lines; put milestone-specific detail in the briefs, not here.

## Don'ts

- Don't add ROS 2, Isaac Sim, C++ or Hydra in v1 (see DESIGN.md §8).
- Don't start work outside the current milestone's scope; note ideas in PROGRESS.md under "Later".
- Don't claim results that no script produced. Negative results are reported, not hidden.
