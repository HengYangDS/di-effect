# Tasks: govern-script-private-access-exceptions

______________________________________________________________________

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the scope is limited to exception governance, not private-access detection logic.
- [x] 0.2 Route the change to `proof-baseline`.

______________________________________________________________________

## Implementation

- [x] 1.1 Upgrade `script_private_access` policy loading to structured exceptions with
  owner/reason/expiry metadata and a review window.
- [x] 1.2 Migrate the tracked exception inventory in `script_private_access.toml`.
- [x] 1.3 Add policy-loader tests for valid and near-expiry exceptions.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted pytest for the new policy loader and existing script-private-access checker.
- [x] 2.2 Run `ruff check`, the direct `check_script_private_access` gate, and `git diff --check`.
