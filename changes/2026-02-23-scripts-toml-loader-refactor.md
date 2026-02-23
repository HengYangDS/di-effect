# Scripts Config Loader Refactor

## Date

2026-02-23

---

## Summary

- switched scripts to di_effect_stdlib JSON/TOML loaders
- removed scripts/\_shared/\_toml wrapper
- aligned compat import guidance with new TOML loader path

---

## Impacted Modules

- scripts/\_shared/\_config.py
- scripts/\_shared/\_pyproject_io.py
- scripts/\_shared/\_pyproject_layout.py
- scripts/checks/check_compat_imports.py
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

## Migration Notes

- scripts should import di_effect_stdlib.config.loaders.files.load_toml_file/load_json_file directly
