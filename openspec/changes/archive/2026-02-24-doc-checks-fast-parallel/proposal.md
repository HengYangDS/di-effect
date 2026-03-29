---
id: CHG-20260224-doc-checks-fast-parallel
status: accepted
owner: unassigned
date: 2026-02-24
summary: Add `--jobs` to control parallel command workers in `run_doc_checks_fast`.
links:
  spec:
  decision:
ssot_refs: []
---

# Fast Doc Checks Parallelism

---

## Summary

- Add `--jobs` to control parallel command workers in `run_doc_checks_fast`.
- Extend fast doc checks to include markdown line-break, format, and structure checks.
- Run line-break checks before mdformat and parallelize markdown lint with secondary tasks.
- Keep mermaid/doc link checks path-scoped while parallelizing secondary tasks.
- Normalize doc-check script import order to satisfy Ruff and align module layout.
- Replace CLI smoke job magic numbers with named constants.
- Simplify doc-check step builders to return lists directly (Ruff RET504).

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/run/run_doc_checks_fast.py](../../../../scripts/run/run_doc_checks_fast.py)
- [scripts/checks/check_cli_smoke.py](../../../../scripts/checks/check_cli_smoke.py)
- `scripts/_shared/_doc_utils.py`
- `scripts/_shared/_doc_checks.py`
- [scripts/checks/check_adr_metadata.py](../../../../scripts/checks/check_adr_metadata.py)
- [scripts/checks/check_doc_anchors.py](../../../../scripts/checks/check_doc_anchors.py)
- [scripts/checks/check_doc_modules.py](../../../../scripts/checks/check_doc_modules.py)
- [scripts/checks/check_doc_naming.py](../../../../scripts/checks/check_doc_naming.py)
- [scripts/checks/check_doc_registry.py](../../../../scripts/checks/check_doc_registry.py)
- [scripts/checks/check_noncanonical_artifact_paths.py](../../../../scripts/checks/check_noncanonical_artifact_paths.py)
- [scripts/checks/check_markdown_format.py](../../../../scripts/checks/check_markdown_format.py)
- [scripts/checks/check_markdown_line_breaks.py](../../../../scripts/checks/check_markdown_line_breaks.py)
- [scripts/checks/check_markdown_lint.py](../../../../scripts/checks/check_markdown_lint.py)
- [scripts/checks/check_markdown_structure.py](../../../../scripts/checks/check_markdown_structure.py)
- [scripts/checks/check_mermaid_label_len.py](../../../../scripts/checks/check_mermaid_label_len.py)
- [scripts/checks/check_mermaid_render.py](../../../../scripts/checks/check_mermaid_render.py)
- [scripts/checks/check_no_cjk.py](../../../../scripts/checks/check_no_cjk.py)
- [scripts/checks/check_ssot_metadata.py](../../../../scripts/checks/check_ssot_metadata.py)
- [scripts/checks/check_superseded_adr_refs.py](../../../../scripts/checks/check_superseded_adr_refs.py)
- [scripts/checks/check_version_history.py](../../../../scripts/checks/check_version_history.py)
- [scripts/maintenance/add_doc_dates.py](../../../../scripts/maintenance/add_doc_dates.py)
- [scripts/run/run_markdown_format.py](../../../../scripts/run/run_markdown_format.py)
- [scripts/maintenance/generate_docs_toctree.py](../../../../scripts/maintenance/generate_docs_toctree.py)
- [scripts/maintenance/normalize_markdown_eof.py](../../../../scripts/maintenance/normalize_markdown_eof.py)
- [scripts/maintenance/normalize_markdown_thematic_breaks.py](../../../../scripts/maintenance/normalize_markdown_thematic_breaks.py)
- [scripts/run/run_doc_checks.py](../../../../scripts/run/run_doc_checks.py)
- [scripts/run/run_markdown_format.py](../../../../scripts/run/run_markdown_format.py)
- [scripts/run/run_vale.py](../../../../scripts/run/run_vale.py)
- [scripts/sync/update_design_doc_counts.py](../../../../scripts/sync/update_design_doc_counts.py)

---

## Spec Delta

- None.

---

## Risks

- Low: fast doc checks do slightly more work; parallel execution may increase local CPU use.

---

## Validation

- `python -m pre_commit run --all-files`
- `python -m scripts.run.run_policy`
- `python -m scripts.run.run_tests`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Use `--jobs` to tune parallelism for `scripts.run.run_doc_checks_fast` if needed.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
