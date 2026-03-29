---
id: CHG-20260223-scripts-toml-loader-refactor
status: accepted
owner: unassigned
date: 2026-02-23
summary: switched scripts to di_effect_stdlib JSON/TOML loaders.
links:
  spec:
  decision:
ssot_refs: []
---

# Scripts Config Loader Refactor

---

## Summary

- switched scripts to di_effect_stdlib JSON/TOML loaders
- removed scripts/\_shared/\_toml wrapper
- aligned compat import guidance with new TOML loader path

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- scripts/\_shared/\_config.py
- scripts/\_shared/\_pyproject_io.py
- scripts/\_shared/\_pyproject_layout.py
- [scripts/checks/check_compat_imports.py](../../../../scripts/checks/check_compat_imports.py)
- scripts/\_shared/\_toml.py (removed)

---

## Spec Delta

- none

---

## Risks

- TOML parse errors now surface as ConfigError-wrapped ValueError in scripts

---

## Validation

- python -m scripts.checks.check_module_layout (DI_EFFECT_MODULE_LAYOUT_FULL=1)

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- scripts should import di_effect_stdlib.config.loaders.files.load_toml_file/load_json_file directly

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
