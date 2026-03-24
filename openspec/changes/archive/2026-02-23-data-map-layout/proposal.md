---
id: CHG-20260223-data-map-layout
status: accepted
owner: unassigned
date: 2026-02-23
summary: Clarified the module layout validation command for data map snapshot changes.
links:
  spec:
  decision:
ssot_refs: []
---

# Fix Data Map Script Divider Spacing

---

## Summary

- Clarified the module layout validation command for data map snapshot changes.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- None (documentation only).

---

## Spec Delta

- None.

---

## Risks

- None.

---

## Validation

- `python -m scripts.checks.check_module_layout` (set `DI_EFFECT_MODULE_LAYOUT_FULL=1` for full
  scan)

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
