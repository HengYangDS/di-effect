# Tasks: Restore Historical Compatibility Exports

---

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-04-01

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm current `dev` regressions on logging typing fallback and explicit map-backend
  import failures.
- [x] 0.2 Scope the repair to historical exports and optional-backend import behavior only.

---

## Implementation

- [x] 1.1 Restore compatibility exports on `logging.core`, `mcp.runtime.clients`, and
  `scripts.run.governance.policy`.
- [x] 1.2 Restore explicit optional-backend import failures in
  `di_effect_foundation.runtime.map_backend`.

---

## Validation

- [x] 2.1 Run targeted pytest coverage for logging compatibility, map backend compatibility, MCP
  clients, lint gate policy, and run policy wrappers.
- [x] 2.2 Validate the active OpenSpec change set.

---

## Closeout

- [x] 3.1 Archive the change after merge and live spec synchronization.
