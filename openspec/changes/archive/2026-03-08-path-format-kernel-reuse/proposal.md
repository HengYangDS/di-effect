---
id: CHG-20260308-path-format-kernel-reuse
status: accepted
owner: unassigned
date: 2026-03-08
summary: Replaced duplicated repo-relative path formatters in `packages/` and `scripts/` with the shared `di_effect_tooling.repo.paths.formatting.format_path` kernel.
links:
  spec:
  decision:
ssot_refs: []
---

# Path Format Kernel Reuse

---

## Summary

- Replaced duplicated repo-relative path formatters in `packages/` and `scripts/`
  with the shared `di_effect_tooling.repo.paths.formatting.format_path` kernel.

- Removed local wrappers that only mirrored `try/relative_to/except` logic and
  now call one canonical path-format implementation.

- Kept behavior stable while reducing duplicate code surface and drift risk.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-tooling/src/di_effect_tooling/cli/inventory.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/cli/inventory.py)
- [scripts/checks/check_format_template_schema.py](../../../../scripts/checks/check_format_template_schema.py)
- [scripts/generate/generate_resource_registry.py](../../../../scripts/generate/generate_resource_registry.py)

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

  - [packages/di-effect-tooling/src/di_effect_tooling/cli/inventory.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/cli/inventory.py)
  - [scripts/checks/check_format_template_schema.py](../../../../scripts/checks/check_format_template_schema.py)
  - [scripts/generate/generate_resource_registry.py](../../../../scripts/generate/generate_resource_registry.py)

- `python -m pytest tests/unit/scripts/test_check_format_template_schema.py -q --no-cov`
- `python -m scripts.sync.sync_cli_inventory --check`
- `python -m scripts.generate.generate_resource_registry --check`
- `python -m scripts.checks.check_format_template_schema --check`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
