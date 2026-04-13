# Tasks: Enforce task-scoped worktree coordination

______________________________________________________________________

## Status

- State: archived
- Progress: 16/16 completed
- Last Updated: 2026-03-30

______________________________________________________________________

## Completed Work

- Added `di_effect_tooling.repo.worktree_runtime` to parse worktree state, normalize task branch
  names, derive canonical sibling task worktree paths, and evaluate primary-checkout drift.
- Added `scripts/checks/check_primary_worktree_branch.py` with explicit pass/fail/skip reporting
  and an opt-in `--repair` path.
- Added `scripts/git/create_task_worktree.py` to materialize the canonical task worktree path from
  the task branch contract.
- Extended task contracts with `task_branch`, `depends_on_task_ids`, and `context_refs`.
- Extended claim leases with checkout-root, checkout-branch, checkout-kind, primary-root, and
  expected task-worktree metadata.
- Added task handoff capsules and task-state projection for handoff refs and next action.
- Extended coordination, board, projection, and score analysis to surface checkout mismatch,
  shared-checkout contention, blocked dependencies, and durable handoff readiness.
- Extended commit coordination to reject primary drift, cross-checkout claim reuse, and task-branch
  mismatches.
- Added or updated unit coverage for worktree runtime, primary-branch checks, task worktree
  creation, command wiring, and the new durable handoff flow.
- Ran targeted unit validation with `pytest --no-cov` across the affected tooling, scripts, and
  control-plane test files.

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the real failure mode is task/checkout/session identity drift, not only primary
  branch drift.
- [x] 0.2 Keep the mechanism inside existing control-plane state and claim leases instead of
  inventing a second registry.

______________________________________________________________________

## Implementation

- [x] 1.1 Add reusable worktree runtime helpers under `di_effect_tooling.repo`.
- [x] 1.2 Add the explicit `check_primary_worktree_branch` and `create_task_worktree` command
  surfaces.
- [x] 1.3 Persist `task_branch`, dependency links, and context refs in task contracts.
- [x] 1.4 Bind claims to canonical checkout metadata and reject primary-checkout claims.
- [x] 1.5 Add durable task handoff capsules and project them back into task state.
- [x] 1.6 Surface checkout mismatch and shared-checkout contention in board and diagnostics.
- [x] 1.7 Enforce checkout/task-branch alignment in commit planning and execution.

______________________________________________________________________

## Validation

- [x] 2.1 Add targeted unit coverage for worktree parsing and safe repair behavior.
- [x] 2.2 Add targeted unit coverage for control-plane task/claim/commit/handoff behavior.
- [x] 2.3 Run targeted pytest validation for the affected files.
- [x] 2.4 Run `python -m scripts.sync.sync_cli_inventory` and
  `python -m scripts.generate.generate_completions`.
- [x] 2.5 Run `python -m scripts.run.run_policy --mode fast --changed-only`.

______________________________________________________________________

## Closeout

- [x] 3.1 Decide whether any remaining documentation or profile wiring still assumes agent-scoped
  branch isolation.
- [x] 3.2 Commit the task branch only after generated artifacts and changed-only policy gates are
  green.
