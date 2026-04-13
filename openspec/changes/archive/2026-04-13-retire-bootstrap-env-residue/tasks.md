# Tasks: Retire Bootstrap Env Residue

______________________________________________________________________

## Status

- State: archived
- Progress: 11/11 completed
- Last Updated: 2026-04-13

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the canonical host-env story is already singular elsewhere in the repo.
- [x] 0.2 Confirm `bootstrap_env.py` no longer owns any tracked production bootstrap path.
- [x] 0.3 Confirm the change belongs to `kernel` simplification rather than a new capability.

______________________________________________________________________

## Implementation

- [x] 1.1 Rename the active OpenSpec change to describe retirement rather than preservation.
- [x] 1.2 Delete `scripts.env.bootstrap_env` and its direct tests.
- [x] 1.3 Remove unreleased changelog and lint-baseline residue for the deleted files.
- [x] 1.4 Update planning and OpenSpec references so only the canonical host-env story remains live.

______________________________________________________________________

## Validation

- [x] 2.1 Run codebase search for remaining live tracked `bootstrap_env` references.
- [x] 2.2 Run `openspec validate --changes`.
- [x] 2.3 Run targeted pytest on the surviving environment entrypoints.
- [x] 2.4 Archive the change after closeout and live-spec synchronization.
