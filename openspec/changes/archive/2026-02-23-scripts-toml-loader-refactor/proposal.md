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

______________________________________________________________________

## Summary

- switched scripts to di_effect_stdlib JSON/TOML loaders
- removed scripts/\_shared/\_toml wrapper
- aligned compat import guidance with new TOML loader path

______________________________________________________________________

## Why

- Rationale is captured in Summary and Spec Delta.

______________________________________________________________________

## Impacted Modules

- scripts/\_shared/\_config.py
- scripts/\_shared/\_pyproject_io.py
- scripts/\_shared/\_pyproject_layout.py
- [scripts/checks/check_compat_imports.py](../../../../scripts/checks/check_compat_imports.py)
- scripts/\_shared/\_toml.py (removed)

______________________________________________________________________

## Spec Delta

- none

______________________________________________________________________

## Risks

- TOML parse errors now surface as ConfigError-wrapped ValueError in scripts

______________________________________________________________________

## Validation

- python -m scripts.checks.check_module_layout (DI_EFFECT_MODULE_LAYOUT_FULL=1)

______________________________________________________________________

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

______________________________________________________________________

## Migration Notes

- scripts should use canonical mapping helpers from `di_effect_stdlib.config.loaders.files`

______________________________________________________________________

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
