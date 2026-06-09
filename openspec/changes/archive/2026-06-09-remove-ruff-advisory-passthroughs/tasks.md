# Tasks: remove-ruff-advisory-passthroughs

---

## Status

- State: archived
- Progress: 6/6 completed
- Last Updated: 2026-06-09

---

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm the change is a lightweight single-module repair that does not require design.md.

---

## Implementation

- [x] 1.1 Replace private Ruff advisory token and rule passthrough calls with canonical resolver
  calls.
- [x] 1.2 Remove the unused private passthrough helper definitions.

---

## Validation

- [x] 2.1 Run focused Ruff, module-layout, and strict Ruff advisory unit validation.
