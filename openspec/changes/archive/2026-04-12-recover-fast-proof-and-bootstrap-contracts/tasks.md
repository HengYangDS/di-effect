# Tasks: Recover Fast Proof And Bootstrap Contracts

______________________________________________________________________

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-04-12

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the repair scope is limited to fast proof, helper compatibility, and shared
  bootstrap/archive contracts.
- [x] 0.2 Confirm capability routing for `proof-lane-execution` and
  `control-plane-coordination`.
- [x] 0.3 Record the design decisions for Windows temp-root handling and shared helper reuse.

______________________________________________________________________

## Implementation

- [x] 1.1 Update `scripts.run.run_tests` so direct Windows fast runs no longer force one long
  repo-local `--basetemp` path.
- [x] 1.2 Restore governed proof compatibility helpers and structured report expectations used by
  fast proof and policy tests.
- [x] 1.3 Restore shared bootstrap/archive helper behavior for explicit upstream resolution and
  boundary-safe Windows path handling.
- [x] 1.4 Refresh generated governance artifacts required by the fast policy lane after the repair.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted proof validation:
  `python -m scripts.run.run_tests --fast`
  and
  `python scripts/checks/check_visibility_paths.py`.
- [x] 2.2 Re-run `python -m scripts.run.run_policy --mode fast` and archive the change after local
  closeout is ready.
