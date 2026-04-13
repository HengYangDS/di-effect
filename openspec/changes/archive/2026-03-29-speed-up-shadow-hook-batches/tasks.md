# Tasks: Speed up shadow hook batches

______________________________________________________________________

## Status

- State: archived
- Progress: 11/11 completed
- Last Updated: 2026-03-29

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the Docker shadow runtime bottleneck sits in repeated snapshot
  materialization rather than in the repo-local checks themselves.
- [x] 0.2 Route the behavior change to `proof-lane-execution` and record the execution
  boundary constraints.

______________________________________________________________________

## Implementation

- [x] 1.1 Add serial shared-shadow reuse to `.githooks/_pre_push_execution.py`.
- [x] 1.2 Keep `.githooks/pre-push` thin by delegating serial shadow lifecycle orchestration
  to the private execution helper.
- [x] 1.3 Collapse duplicate tracked and untracked snapshot probes in
  `scripts.run.run_docker_shadow_exec`.
- [x] 1.4 Collapse shadow sync-back delta discovery to one porcelain-status probe and shared
  parser logic.

______________________________________________________________________

## Validation

- [x] 2.1 Add targeted unit coverage for serial shared-shadow reuse and the merged snapshot
  probe behavior.
- [x] 2.2 Run targeted `pytest --no-cov` for the updated hook and shadow execution tests.
- [x] 2.3 Run targeted `ruff check` for the touched hook, runtime, and test files.
- [x] 2.4 Add regression coverage for rename/delete/untracked classification in the shared
  shadow delta parser.

______________________________________________________________________

## Closeout

- [x] 3.1 Push the change to `origin/dev` and archive it after the live capability spec absorbs
  the retained delta.
