# Tasks: Fallback primary tools env local

______________________________________________________________________

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-04-02

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm the design choice to keep fallback logic inside `di_effect_tooling.repo.env`.

______________________________________________________________________

## Implementation

- [x] 1.1 Add primary-worktree tools env fallback to repo env resolution helpers.
- [x] 1.2 Add focused repo env and MCP template tests for task-worktree fallback behavior.
- [x] 1.3 Inspect the resulting diff to confirm no unrelated runtime or provider behavior changed.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted repo env and MCP config tests for the fallback behavior.
- [x] 2.2 Run focused OpenSpec and structural validation for the touched defaults-governance slice.
