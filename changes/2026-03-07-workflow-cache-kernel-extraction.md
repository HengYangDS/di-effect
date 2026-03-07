# Workflow Cache Kernel Extraction

## Date

2026-03-07

---

## Summary

- Extracted a reusable cache kernel under `di_effect_tooling.workflow.cache` for:
  cache enablement resolution, cache path resolution, and cache-entry JSON IO.
- Rewired high-churn markdown and CLI inventory scripts to use the shared kernel
  instead of duplicating per-script cache plumbing.
- Preserved script behavior and CLI contracts while reducing duplicated cache code.

---

## Impacted Modules

- `packages/di-effect-tooling/src/di_effect_tooling/workflow/cache.py`
- `scripts/sync/sync_cli_inventory.py`
- `scripts/checks/check_markdown_format.py`
- `scripts/checks/check_markdown_line_breaks.py`
- `scripts/checks/check_markdown_structure.py`
- `scripts/run/run_markdown_format.py`

---

## Spec Delta

- Added a shared workflow-level cache helper API:
  `resolve_cache_enabled`, `resolve_cache_path`,
  `load_cache_entries`, `save_cache_entries`.
- Markdown formatting and CLI inventory sync scripts now delegate cache plumbing
  to this SSOT helper instead of implementing local duplicates.
- Markdown structural checks now share the same cache helper contract
  (`line_breaks`, `structure`, and `format` families).

---

## Risks

- Low risk: behavior-preserving refactor focused on infrastructure code paths.
- If downstream code relied on private helper internals, those internals now
  route through shared helpers.

---

## Validation

- `python -m ruff check packages/di-effect-tooling/src/di_effect_tooling/workflow/cache.py`
  `scripts/sync/sync_cli_inventory.py`
  `scripts/checks/check_markdown_format.py`
  `scripts/checks/check_markdown_line_breaks.py`
  `scripts/checks/check_markdown_structure.py`
  `scripts/run/run_markdown_format.py`
- `python -m scripts.sync.sync_cli_inventory --help`
- `python -m scripts.checks.check_markdown_format --help`
- `python -m scripts.checks.check_markdown_line_breaks --help`
- `python -m scripts.checks.check_markdown_structure --help`
- `python -m scripts.run.run_markdown_format --help`

---

## Migration Notes

- No migration required; CLI flags and exit semantics are unchanged.
