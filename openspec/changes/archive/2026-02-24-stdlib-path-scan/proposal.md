---
id: CHG-20260224-stdlib-path-scan
status: accepted
owner: unassigned
date: 2026-02-24
summary: Added generic path scanning helpers for glob- and suffix-based file discovery.
links:
  spec:
  decision:
ssot_refs: []
---

# Stdlib Path Scan Generalization

---

## Summary

- Added generic path scanning helpers for glob- and suffix-based file discovery.
- Added shared default skip sets for common artifact/cache directories.
- Added root-relative glob expansion for non-recursive artifact and tooling patterns.
- Refactored text path expansion to reuse the generic scanner with suffix selection.
- Reused the scanner in script doc path resolution to avoid duplicated rglob logic.
- Extended text path expansion to support shared skip parts by default.
- Reused the scanner in Python scan checks to consolidate suffix filtering.
- Reused shared skip sets for scan-heavy checks, pyan analysis, and API inventory scans.
- Reused root-glob scanning for artifact hygiene, tools state, baseline, and dependency checks.
- Applied shared skip sets to Mermaid render and Markdown normalization tooling.
- Unified doc anchor exclusions with shared skip parts and case-insensitive filtering.
- Aligned fast doc checks with shared skip parts for diff-based scans.
- Removed the thin text path wrapper; use the io.path_scan helpers directly.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-stdlib/src/di_effect_stdlib/io/path_scan.py](../../../../packages/di-effect-stdlib/src/di_effect_stdlib/io/path_scan.py)
- `scripts/_shared/_doc_utils.py`
- `scripts/_shared/_pyproject_layout.py`
- [scripts/benchmarks/baseline.py](../../../../scripts/benchmarks/baseline.py)
- [scripts/checks/check_adr_metadata.py](../../../../scripts/checks/check_adr_metadata.py)
- [scripts/checks/check_compat_imports.py](../../../../scripts/checks/check_compat_imports.py)
- [scripts/checks/check_bom.py](../../../../scripts/checks/check_bom.py)
- [scripts/checks/check_cli_framework.py](../../../../scripts/checks/check_cli_framework.py)
- [scripts/checks/check_doc_anchors.py](../../../../scripts/checks/check_doc_anchors.py)
- [scripts/checks/check_doc_modules.py](../../../../scripts/checks/check_doc_modules.py)
- [scripts/checks/check_doc_naming.py](../../../../scripts/checks/check_doc_naming.py)
- [scripts/checks/check_doc_registry.py](../../../../scripts/checks/check_doc_registry.py)
- [scripts/checks/check_cli_completions.py](../../../../scripts/checks/check_cli_completions.py)
- [scripts/checks/check_config_layout.py](../../../../scripts/checks/check_config_layout.py)
- [scripts/checks/check_dependency_floor.py](../../../../scripts/checks/check_dependency_floor.py)
- [scripts/checks/check_internal_imports.py](../../../../scripts/checks/check_internal_imports.py)
- [scripts/checks/check_noncanonical_artifact_paths.py](../../../../scripts/checks/check_noncanonical_artifact_paths.py)
- [scripts/checks/check_markdown_format.py](../../../../scripts/checks/check_markdown_format.py)
- [scripts/checks/check_markdown_line_breaks.py](../../../../scripts/checks/check_markdown_line_breaks.py)
- [scripts/checks/check_markdown_lint.py](../../../../scripts/checks/check_markdown_lint.py)
- [scripts/checks/check_markdown_structure.py](../../../../scripts/checks/check_markdown_structure.py)
- [scripts/checks/check_mermaid_label_len.py](../../../../scripts/checks/check_mermaid_label_len.py)
- [scripts/checks/check_module_layout.py](../../../../scripts/checks/check_module_layout.py)
- [scripts/checks/check_mermaid_render.py](../../../../scripts/checks/check_mermaid_render.py)
- [scripts/checks/check_no_cjk.py](../../../../scripts/checks/check_no_cjk.py)
- [scripts/checks/check_optional_dependencies.py](../../../../scripts/checks/check_optional_dependencies.py)
- [scripts/checks/check_optional_extras.py](../../../../scripts/checks/check_optional_extras.py)
- [scripts/checks/check_py36_compat.py](../../../../scripts/checks/check_py36_compat.py)
- [scripts/checks/check_require_callable.py](../../../../scripts/checks/check_require_callable.py)
- [scripts/checks/check_root_artifacts.py](../../../../scripts/checks/check_root_artifacts.py)
- [scripts/checks/check_ssot_metadata.py](../../../../scripts/checks/check_ssot_metadata.py)
- [scripts/checks/check_superseded_adr_refs.py](../../../../scripts/checks/check_superseded_adr_refs.py)
- [scripts/checks/check_tools_state.py](../../../../scripts/checks/check_tools_state.py)
- [scripts/checks/check_typevar_imports.py](../../../../scripts/checks/check_typevar_imports.py)
- [scripts/checks/check_version_history.py](../../../../scripts/checks/check_version_history.py)
- [scripts/maintenance/add_doc_dates.py](../../../../scripts/maintenance/add_doc_dates.py)
- [scripts/maintenance/clean_artifacts.py](../../../../scripts/maintenance/clean_artifacts.py)
- [scripts/run/run_markdown_format.py](../../../../scripts/run/run_markdown_format.py)
- [scripts/maintenance/generate_docs_toctree.py](../../../../scripts/maintenance/generate_docs_toctree.py)
- [scripts/maintenance/normalize_markdown_eof.py](../../../../scripts/maintenance/normalize_markdown_eof.py)
- [scripts/maintenance/normalize_markdown_thematic_breaks.py](../../../../scripts/maintenance/normalize_markdown_thematic_breaks.py)
- [scripts/maintenance/normalize_module_layout.py](../../../../scripts/maintenance/normalize_module_layout.py)
- [scripts/maintenance/normalize_tools_state.py](../../../../scripts/maintenance/normalize_tools_state.py)
- [scripts/maintenance/summarize_assumptions.py](../../../../scripts/maintenance/summarize_assumptions.py)
- [scripts/run/run_doc_checks.py](../../../../scripts/run/run_doc_checks.py)
- [scripts/run/run_markdown_format.py](../../../../scripts/run/run_markdown_format.py)
- [scripts/run/run_mypy.py](../../../../scripts/run/run_mypy.py)
- [scripts/run/run_pyan.py](../../../../scripts/run/run_pyan.py)
- [scripts/run/run_public_api_inventory.py](../../../../scripts/run/run_public_api_inventory.py)
- [scripts/run/run_doc_checks_fast.py](../../../../scripts/run/run_doc_checks_fast.py)
- [scripts/run/run_vale.py](../../../../scripts/run/run_vale.py)
- [scripts/smoke/smoke_artifact_hygiene.py](../../../../scripts/smoke/smoke_artifact_hygiene.py)
- [scripts/sync/update_design_doc_counts.py](../../../../scripts/sync/update_design_doc_counts.py)
- [tests/conftest.py](../../../../tests/conftest.py)
- [tests/unit/di_effect_stdlib/test_io_path_scan.py](../../../../tests/unit/di_effect_stdlib/test_io_path_scan.py)
- [tests/unit/di_effect_stdlib/test_text_paths.py](../../../../tests/unit/di_effect_stdlib/test_text_paths.py)

---

## Spec Delta

- None.

---

## Risks

- Low: path expansion order for multi-suffix scans is now normalized by the shared helper.
- Low: Markdown scans now skip shared cache/tooling parts by default.
- Medium: text path helper removed; deprecated imports now fail and must migrate.

---

## Validation

```bash
python -m pytest tests/unit/di_effect_stdlib/test_io_path_scan.py --no-cov
python -m pytest tests/unit/di_effect_stdlib/test_text_paths.py --no-cov
```

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Use `di_effect_stdlib.io.path_scan.iter_repo_paths_by_suffix(root, paths, suffixes=('.md',))`.
- No compatibility shim is provided; update imports directly.
- If a custom skip set is needed, pass `skip_roots` or `skip_parts` explicitly.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
