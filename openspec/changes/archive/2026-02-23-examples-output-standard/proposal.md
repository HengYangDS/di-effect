---
id: CHG-20260223-examples-output-standard
status: accepted
owner: unassigned
date: 2026-02-23
summary: Standardize example output using shared ConsoleOutput helper for structured, consistent logs.
links:
  spec:
  decision:
ssot_refs: []
---

# Standardize Example Output

---

## Summary

Standardize example output using shared `ConsoleOutput` helper for structured, consistent logs.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [examples/\*\*](../../../../examples)
- [packages/di-effect-stdlib/src/di_effect_stdlib/logging/output.py](../../../../packages/di-effect-stdlib/src/di_effect_stdlib/logging/output.py)

---

## Spec Delta

- None.

---

## Risks

- Output formatting changes may affect users relying on exact example text.

---

## Validation

- Not run (not requested).

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
