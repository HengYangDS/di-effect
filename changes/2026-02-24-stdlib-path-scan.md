# Stdlib Path Scan Generalization

## Date

2026-02-24

---

## Summary

- Added generic path scanning helpers for glob- and suffix-based file discovery.
- Refactored Markdown path expansion to reuse the generic scanner.
- Reused the scanner in script doc path resolution to avoid duplicated rglob logic.
- Reused the scanner in Python scan checks to consolidate suffix filtering.
- Reused the scanner for config and maintenance checks previously using direct rglob calls.

---

## Impacted Modules

- `packages/di-effect-stdlib/src/di_effect_stdlib/io/path_scan.py`
- `packages/di-effect-stdlib/src/di_effect_stdlib/text/markdown_paths.py`
- `scripts/_shared/_doc_utils.py`
- `scripts/checks/check_compat_imports.py`
- `scripts/checks/check_bom.py`
- `scripts/checks/check_cli_framework.py`
- `scripts/checks/check_cli_completions.py`
- `scripts/checks/check_config_layout.py`
- `scripts/checks/check_internal_imports.py`
- `scripts/checks/check_module_layout.py`
- `scripts/checks/check_optional_dependencies.py`
- `scripts/checks/check_optional_extras.py`
- `scripts/checks/check_py36_compat.py`
- `scripts/checks/check_require_callable.py`
- `scripts/checks/check_typevar_imports.py`
- `scripts/maintenance/generate_docs_toctree.py`
- `scripts/maintenance/normalize_module_layout.py`
- `scripts/maintenance/summarize_assumptions.py`
- `scripts/run/run_mypy.py`
- `scripts/run/run_pyan.py`
- `scripts/run/run_vale.py`
- `tests/unit/di_effect_stdlib/test_io_path_scan.py`

---

## Spec Delta

- None.

---

## Risks

- Low: path expansion order for multi-suffix scans is now normalized by the shared helper.

---

## Validation

```bash
python -m pytest tests/unit/di_effect_stdlib/test_io_path_scan.py \
  tests/unit/di_effect_stdlib/test_text_markdown_paths.py --no-cov
```
