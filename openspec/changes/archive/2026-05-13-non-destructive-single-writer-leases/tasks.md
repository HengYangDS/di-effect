# Tasks: Non-Destructive Single-Writer Leases

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-05-13

---

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm design decisions for lease authority, process diagnostics, and stale takeover.

---

## Implementation

- [x] 1.1 Add active writer lease discovery and conflict reporting.
- [x] 1.2 Switch single-writer CLI and checkout guardrails to lease-aware blocking.
- [x] 1.3 Preserve process-session reporting as diagnostic-only and non-mutating.
- [x] 1.4 Update DEC/runbook guidance and generated command artifacts after command behavior
  changes.

---

## Validation

- [x] 2.1 Run targeted unit and command-plane validation for the changed behavior.
- [x] 2.2 Run OpenSpec, decision, worktree, policy, and closeout validation.
