# Tasks: govern-path-resolution-wrapper-exceptions

______________________________________________________________________

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the scope is limited to exception governance, not wrapper-detection logic.
- [x] 0.2 Route the change to `proof-baseline`.

______________________________________________________________________

## Implementation

- [x] 1.1 Upgrade `path_resolution_wrappers` policy loading to structured exceptions with
  owner/reason/expiry metadata and a review window.
- [x] 1.2 Add governance configuration while preserving the empty tracked wrapper inventory.
- [x] 1.3 Add policy-loader tests for valid and near-expiry exceptions.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted pytest for the new policy loader and existing path-resolution wrapper
  checker.
- [x] 2.2 Run `ruff check`, the direct `check_path_resolution_wrappers` gate, and
  `git diff --check`.
