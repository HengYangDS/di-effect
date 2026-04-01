# Tasks: Structured CLI report payloads

---

## Status

- State: in-progress
- Progress: 8/9 completed
- Last Updated: 2026-04-01

---

## Change Preparation

- [x] 0.1 Confirm the report contract gap is metadata reuse, not human-facing layout drift.
- [x] 0.2 Route the change to `proof-lane-execution` instead of creating a second CLI output
  contract.

---

## Implementation

- [x] 1.1 Add shared section payload helpers for governed CLI reports.
- [x] 1.2 Extend shared report emission so JSON mode can carry structured metadata without changing
  plain-text streams.
- [x] 1.3 Migrate check-reporting, MCP CLI, and resource command report surfaces onto the shared
  section payload contract.

---

## Validation

- [x] 2.1 Run targeted regression tests for output, MCP CLI, resources, and usage/help reports.
- [x] 2.2 Run the fast policy lane after the OpenSpec delta is in place.
- [x] 2.3 Keep check-script failure report proof aligned with the structured payload contract.

---

## Closeout

- [ ] 3.1 Archive the change after it is merged and promoted.
