---
id: CHG-20260223-stdlib-json-loader-encoding
status: accepted
owner: unassigned
date: 2026-02-23
summary: updated JSON config loader to read UTF-8 with BOM when present.
links:
  spec:
  decision:
ssot_refs: []
---

# Stdlib JSON Loader Encoding Update

---

## Summary

- updated JSON config loader to read UTF-8 with BOM when present

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/files.py](../../../../packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/files.py)

---

## Spec Delta

- none

---

## Risks

- none

---

## Validation

- python -m scripts.checks.check_module_layout (DI_EFFECT_MODULE_LAYOUT_FULL=1)

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- JSON config files may include UTF-8 BOM without causing parse errors

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
