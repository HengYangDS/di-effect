# Tasks: Surface Local Control Plane Mode

______________________________________________________________________

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm proposal scope and route the change to `control-plane-coordination`.
- [x] 0.2 Confirm the boundary is local-first visibility only, not provider-backed mutation.
- [x] 0.3 Add the delta spec for execution-mode reporting.

______________________________________________________________________

## Implementation

- [x] 1.1 Add a reusable `execution_mode` helper that reports mutation plane, authority plane, and
  authority readiness.
- [x] 1.2 Surface execution-mode data in `agents doctor`, `agents status --json`, and generated
  board output.
- [x] 1.3 Align tracked coordination/worktree documentation with the current local-first runtime.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted `di_effect_cli`, repo-local MCP bootstrap, and Windows-safe IDE/worktree
  unit tests without coverage gating.
- [x] 2.2 Run `python -m ruff check` on changed Python files.
- [x] 2.3 Run `python -m scripts.run.run_policy --mode fast --changed-only`.
- [x] 2.4 Archive the change after task-branch integration and live spec synchronization.
