---
id: CHG-20260223-policy-doc-checks-paths
status: accepted
owner: unassigned
date: 2026-02-23
summary: Added path-aware SSOT doc checks using shared markdown path expansion.
links:
  spec:
  decision:
ssot_refs: []
---

# Scope SSOT Doc Checks to Changed Paths

---

## Summary

- Added path-aware SSOT doc checks using shared markdown path expansion.
- Policy now passes changed SSOT markdown paths to doc checks to reduce runtime.
- Doc anchor scan avoids Path.is_relative_to for older Python compatibility.
- Unified Markdown path expansion across doc checks, formatting, and maintenance tooling.
- Added doc check path scoping and `--doc-jobs` passthrough for `run_doc_checks`.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- `packages/di-effect-stdlib/src/di_effect_stdlib/text/paths.py`
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [scripts/checks/check_doc_anchors.py](../../../../scripts/checks/check_doc_anchors.py)
- [scripts/checks/check_doc_registry.py](../../../../scripts/checks/check_doc_registry.py)
- [scripts/checks/check_doc_naming.py](../../../../scripts/checks/check_doc_naming.py)
- [scripts/checks/check_superseded_adr_refs.py](../../../../scripts/checks/check_superseded_adr_refs.py)
- [scripts/checks/check_mermaid_label_len.py](../../../../scripts/checks/check_mermaid_label_len.py)
- [scripts/checks/check_markdown_lint.py](../../../../scripts/checks/check_markdown_lint.py)
- [scripts/checks/check_mermaid_render.py](../../../../scripts/checks/check_mermaid_render.py)
- [scripts/checks/check_no_cjk.py](../../../../scripts/checks/check_no_cjk.py)
- [scripts/checks/check_ssot_metadata.py](../../../../scripts/checks/check_ssot_metadata.py)
- [scripts/checks/check_version_history.py](../../../../scripts/checks/check_version_history.py)
- [scripts/checks/check_doc_modules.py](../../../../scripts/checks/check_doc_modules.py)
- [scripts/checks/check_noncanonical_artifact_paths.py](../../../../scripts/checks/check_noncanonical_artifact_paths.py)
- [scripts/run/run_doc_checks.py](../../../../scripts/run/run_doc_checks.py)
- [scripts/run/run_doc_checks_fast.py](../../../../scripts/run/run_doc_checks_fast.py)
- [scripts/run/run_markdown_format.py](../../../../scripts/run/run_markdown_format.py)
- `scripts/_shared/_doc_utils.py`
- [scripts/maintenance/add_doc_dates.py](../../../../scripts/maintenance/add_doc_dates.py)
- [scripts/run/run_markdown_format.py](../../../../scripts/run/run_markdown_format.py)
- [scripts/maintenance/normalize_markdown_eof.py](../../../../scripts/maintenance/normalize_markdown_eof.py)
- [scripts/maintenance/normalize_markdown_thematic_breaks.py](../../../../scripts/maintenance/normalize_markdown_thematic_breaks.py)
- [scripts/sync/update_design_doc_counts.py](../../../../scripts/sync/update_design_doc_counts.py)

---

## Spec Delta

- None.

---

## Risks

- Changed-only policy runs now scope SSOT doc checks to changed markdown files; full policy still
  scans all docs.

---

## Validation

- `python -m scripts.run.run_policy`
- `python -m scripts.run.run_tests`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
