---
name: start-milestone
description: Start a StuckSense milestone session. Loads its brief, sets up the branch and agrees a plan with Nischay before any code.
argument-hint: "[milestone-number]"
disable-model-invocation: true
---

Start milestone M$ARGUMENTS of StuckSense.

1. **Load context.** CLAUDE.md, DESIGN.md and docs/dev/PROGRESS.md are already loaded. Read `docs/dev/milestones/M$ARGUMENTS.md`. If it still says STUB, stop and tell Nischay the previous milestone's handoff wasn't done.
2. **Check state.** Run `git status`, `git branch --show-current` and `git log --oneline -5`. The working tree must be clean and `main` must be up to date (`git pull`). If not, report it and ask before continuing.
3. **Branch.** Create and switch to the branch named in the brief (for example `git switch -c m1-engine`).
4. **Summarize in 5–8 lines** what this milestone builds and why it matters for the research question.
5. **Plan.** Turn the brief's build list into an ordered task list. For each task, say whether it is *you write* or *guided (Nischay writes the core)*, per CLAUDE.md. List the tests you will add for each task.
6. **Open decisions.** List the brief's open decisions, with your recommendation for each and a one-line reason. Ask Nischay to confirm.
7. **Wait** for Nischay's go-ahead before writing code. Then work task by task: explain → write tests → implement (or guide) → run tests → commit with a Conventional Commit message. Pause after each task for him to review.
