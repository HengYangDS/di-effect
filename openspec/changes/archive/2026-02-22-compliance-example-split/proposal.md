---
id: CHG-20260222-compliance-example-split
status: accepted
owner: unassigned
date: 2026-02-22
summary: Split the stage 4 compliance example into focused helper modules and keep the entrypoint thin.
links:
  spec:
  decision:
ssot_refs: []
---

# Split Stage 4 Compliance Example

---

## Summary

Split the stage 4 compliance example into focused helper modules and keep the entrypoint thin.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [examples/advanced_production/compliance.py](../../../../examples/advanced_production/compliance.py)
- [examples/advanced_production/\_compliance/](../../../../examples/advanced_production/_compliance)

---

## Spec Delta

- No behavior changes; code moved for clarity.

---

## Risks

- None.

---

## Validation

- Pre-commit (RUN-96).

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
