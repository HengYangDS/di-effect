# Stdlib JSON Loader Encoding Update

## Date

2026-02-23

---

## Summary

- updated JSON config loader to read UTF-8 with BOM when present

---

## Impacted Modules

- packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/files.py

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

## Migration Notes

- JSON config files may include UTF-8 BOM without causing parse errors
