# Tasks: Pre-Push Full Policy Timing Budget

---

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-05-25

---

## Change Preparation

- [x] 0.1 Confirm pre-push timing evidence is governed by `proof-lane-execution`.
- [x] 0.2 Confirm the fix preserves full-policy publication semantics.

---

## Implementation

- [x] 1.1 Add a dedicated `policy_full` pre-push timing budget row.
- [x] 1.2 Route the triggered full policy step to the `policy_full` timing stage.
- [x] 1.3 Initialize runtime telemetry with the `policy_full` stage.

---

## Validation

- [x] 2.1 Add focused tests for the full-policy timing stage and budget defaults.
- [x] 2.2 Run focused hook tests, OpenSpec validation, skill gates, and changed-scope policy.
