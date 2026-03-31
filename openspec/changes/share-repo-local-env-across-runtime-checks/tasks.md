# Tasks: Share Repo-Local Env Across Runtime Checks

---

## Status

- State: in-progress
- Progress: 9/10 completed
- Last Updated: 2026-03-31

---

## Change Preparation

- [x] 0.1 Confirm the change stays within tracked repo-local env and readiness semantics.
- [x] 0.2 Route the change to `runtime-readiness` instead of introducing a new capability.
- [x] 0.3 Add the delta spec for task-worktree env overlay and auth-probe semantics.

---

## Implementation

- [x] 1.1 Reuse the repo env loader for MCP template variable rendering.
- [x] 1.2 Let task worktrees fall back to the primary checkout tools env overlay when needed.
- [x] 1.3 Share the same work-tracking env overlay across `agents status` and
  `run_work_tracking_provider`.

---

## Validation

- [x] 2.1 Run targeted unit tests for CLI execution mode, MCP config, repo env, runtime probe, and
  work-tracking provider surfaces.
- [x] 2.2 Run `python -m ruff check` on the touched Python files.
- [x] 2.3 Run task-worktree smoke checks for `agents status --json-lines` and
  `python -m scripts.run.run_work_tracking_provider --provider youtrack --json-output`.
- [ ] 2.4 Archive the change after task-branch integration and live spec synchronization.
