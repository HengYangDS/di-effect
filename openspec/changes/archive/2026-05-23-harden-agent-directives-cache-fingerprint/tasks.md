# Tasks: Harden Agent Directives Cache Fingerprint

---

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-05-23

---

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm design decisions for fingerprint boundary and cache semantics.

---

## Implementation

- [x] 1.1 Replace agent-directive stat tokens with repository-relative content and existence tokens.
- [x] 1.2 Exclude runtime cache directories from directive import-scan fingerprints.

---

## Validation

- [x] 2.1 Run focused tests, ruff checks, and direct cache-hit reproduction.
- [x] 2.2 Run policy/OpenSpec validation and archive the change.
