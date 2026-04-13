# Tasks: Harden proof lane runtime

______________________________________________________________________

## Status

- State: archived
- Progress: 12/12 completed
- Last Updated: 2026-03-28

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm design decisions or record why design is lightweight.

______________________________________________________________________

## Implementation

- [x] 1.1 Stream hook and evidence command output, add heartbeat or timeout controls, and keep
  Docker-backed execution semantics intact.
- [x] 1.2 Tighten new-branch `pre-push` diff derivation and extend regression coverage for changed
  scope recovery.
- [x] 1.3 Enable safe read-only parallelism and cache-backed overrides in `run_policy --mode full`
  without changing full-scan scope.
- [x] 1.4 Update operator-facing docs for the new runtime controls and expected behavior.
- [x] 1.5 Materialize resolved changed-only policy scope into a manifest for nested checks and
  clear inherited manifest scope when repo-wide validation is required.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted unit tests for hook, policy, and evidence-session behavior.
- [x] 2.2 Run `openspec validate --changes` and `python -m scripts.run.run_policy --mode full`, then
  capture the resulting evidence and final task state.
- [x] 2.3 Run `python -m scripts.run.run_policy --mode fast --changed-only` and confirm the
  config-layout hotspot stays manifest-scoped instead of full-scanning.
- [x] 2.4 Land the change through commit/push and then archive or hand off closeout.
