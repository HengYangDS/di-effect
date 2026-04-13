# Tasks: Env Hardening

______________________________________________________________________

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-04-11

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the scope is limited to canonical host-env hardening, checkout-aware
  control-plane runtime state, and the proof-surface repairs required by the same branch.
- [x] 0.2 Confirm capability routing for `runtime-readiness`,
  `control-plane-coordination`, and `proof-lane-execution`.
- [x] 0.3 Record the design decisions for the shared host-env contract, linked-worktree claim
  bootstrap, and package-owned CLI discovery rules.

______________________________________________________________________

## Implementation

- [x] 1.1 Add the tracked host-env contract plus stdlib-safe resolver, doctor/apply flows, and the
  shared locked dependency installer.
- [x] 1.2 Update docs, CI templates, justfile entrypoints, workspace bootstrap, and PyCharm SDK
  sync to reuse the canonical host env and install surfaces.
- [x] 1.3 Persist control-plane executions through the checkout-aware shared agents runtime and keep
  claims/worktree bootstrap convergent across checkouts.
- [x] 1.4 Repair CLI inventory, smoke, completion generation, and changed-only policy targeting for
  package-owned Typer entrypoints and doctor helpers.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted unit tests and focused proof checks for host env, control-plane runtime, CLI
  inventory/completions, and Typer config surfaces.
- [x] 2.2 Re-run `python -m scripts.run.run_policy --mode fast` from the task worktree and confirm
  the remaining spec-delta gate is closed.
