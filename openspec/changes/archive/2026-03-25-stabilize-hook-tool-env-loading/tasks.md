# Tasks: Stabilize Hook Tool Env Loading

______________________________________________________________________

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-03-25

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm scope stays limited to hook env resolution and does not redesign autonomy runtime defaults.
- [x] 0.2 Confirm the live delta covers the quality proof-lane behavior change.
- [x] 0.3 Confirm the design reuses the canonical repo env helper rather than new fallback literals.

______________________________________________________________________

## Implementation

- [x] 1.1 Add a hook-local bridge for canonical tools env resolution.
- [x] 1.2 Update `pre-commit` and `pre-push` compose commands and setup hints to pass the resolved env file.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted hook unit tests and the affected OpenSpec validation checks.
- [x] 2.2 Update task state and evidence before closeout.
