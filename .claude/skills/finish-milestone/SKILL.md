---
name: finish-milestone
description: Finish a StuckSense milestone. Verifies everything, runs the review checklist, writes the context handoff for the next milestone and prepares the pull request.
argument-hint: "[milestone-number]"
disable-model-invocation: true
---

Finish milestone M$ARGUMENTS of StuckSense. Do these steps in order, and stop to report if any step fails.

1. **Verify.**
    - Run `env -u PYTHONPATH uv run ruff format --check .`, `env -u PYTHONPATH uv run ruff check .`, and the full `env -u PYTHONPATH uv run pytest` including slow tests.
    - Check every "Done when" box in `docs/dev/milestones/M$ARGUMENTS.md` and report each one as ✅ or ❌ with evidence.
2. **Stress-test results.** Ask Nischay for the stress-test numbers he measured, or help him run them. They must be recorded before continuing.
3. **Self-review as a strict senior engineer.** Go through the branch diff (`git diff main...HEAD`) and list:
    - bugs and edge cases,
    - untested paths,
    - anything that contradicts DESIGN.md,
    - magic numbers,
    - unclear names.
    Fix what Nischay approves; record the rest under "Known issues".
4. **Understanding check.** Ask Nischay 3 short interview-style questions about the core algorithm of this milestone. Don't give the answers unless he asks. Note any gaps as follow-ups.
5. **Context handoff** (CLAUDE.md → Context handoff):
    - Update `docs/dev/PROGRESS.md`: status, decisions and reasons, public API, deviations, known issues, performance.
    - Rewrite the next milestone's brief `docs/dev/milestones/M<next>.md` from a STUB into a full brief, in the same structure as M1.md, adding everything the next session must know that this session learned.
    - Update DESIGN.md if any definition or default changed.
    - Add a CHANGELOG.md entry for the new version.
    - Commit as `docs: M$ARGUMENTS handoff and M<next> brief`.
6. **Pull request.** Push the branch. Draft the PR body from `.github/pull_request_template.md`, including the results and the GIF. Create the PR with `gh pr create` only if Nischay confirms; otherwise print the body for him to paste.
7. **After merge** (Nischay does this): `git switch main && git pull && git tag v0.$ARGUMENTS.0 && git push --tags`, then start a fresh Claude Code session for the next milestone.
