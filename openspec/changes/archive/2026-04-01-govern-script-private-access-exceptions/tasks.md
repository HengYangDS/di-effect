# Tasks: govern-execution-surface-private-access-exceptions

---

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-04-01

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm the scope is limited to exception governance, not private-access detection logic.
- [x] 0.2 Route the change to `proof-baseline`.

---

## Implementation

- [x] 1.1 Upgrade `execution_surface_private_access` policy loading to structured exceptions with
  owner/reason/expiry metadata and a review window.
- [x] 1.2 Migrate the tracked exception inventory in `execution_surface_private_access.toml`.
- [x] 1.3 Add policy-loader tests for valid and near-expiry exceptions.

---

## Validation

- [x] 2.1 Run targeted pytest for the new policy loader and existing
  execution-surface-private-access checker.
- [x] 2.2 Run `ruff check`, the direct `check_execution_surface_private_access` gate, and
  `git diff --check`.
