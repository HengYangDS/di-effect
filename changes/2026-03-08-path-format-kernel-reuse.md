# Path Format Kernel Reuse

## Date

2026-03-08

---

## Summary

- Replaced duplicated repo-relative path formatters in `packages/` and `scripts/`
  with the shared `di_effect_tooling.repo.paths.formatting.format_path` kernel.
- Removed local wrappers that only mirrored `try/relative_to/except` logic and
  now call one canonical path-format implementation.
- Kept behavior stable while reducing duplicate code surface and drift risk.

---

## Impacted Modules

- `packages/di-effect-tooling/src/di_effect_tooling/cli/inventory.py`
- `scripts/checks/check_format_template_schema.py`
- `scripts/generate/generate_resource_registry.py`

---

## Spec Delta

- Repo-relative path rendering is now SSOT-backed by one helper:
  - `di_effect_tooling.repo.paths.formatting.format_path`
- Removed duplicated private path-format helpers in touched modules:
  - `_docstring_cache_key`
  - `_format_source_path`
  - `_format_rel`
  - `_relpath`

---

## Risks

- None.

---

## Validation

- `python -m ruff check`
  - `packages/di-effect-tooling/src/di_effect_tooling/cli/inventory.py`
  - `scripts/checks/check_format_template_schema.py`
  - `scripts/generate/generate_resource_registry.py`
- `python -m pytest tests/unit/scripts/test_check_format_template_schema.py -q --no-cov`
- `python -m scripts.sync.sync_cli_inventory --check`
- `python -m scripts.generate.generate_resource_registry --check`
- `python -m scripts.checks.check_format_template_schema --check`

---

## Migration Notes

- None.
