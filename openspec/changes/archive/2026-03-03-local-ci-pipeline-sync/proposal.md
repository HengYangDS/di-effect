---
id: CHG-20260303-local-ci-pipeline-sync
status: accepted
owner: unassigned
date: 2026-03-03
summary: Added a Python-based local CI entrypoint (`scripts.run.run_ci_pipeline`) to mirror hosted CI baseline checks.
links:
  spec:
  decision:
ssot_refs: []
---

# Local CI Pipeline Sync

---

## Summary

- Added a Python-based local CI entrypoint
  (`scripts.run.run_ci_pipeline`) to mirror hosted CI baseline checks.

- Updated justfile and CI templates/docs to promote Python-first orchestration under `.config/ci/`.
- Extended script helpers and tests for gitleaks, diagram workflow, and CI template synchronization.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/run/run_ci_pipeline.py](../../../../scripts/run/run_ci_pipeline.py)
- [scripts/run/run_gitleaks_local.py](../../../../scripts/run/run_gitleaks_local.py)
- [scripts/run/run_mermaid_layout_compare.py](../../../../scripts/run/run_mermaid_layout_compare.py)
- [scripts/run/run_diagram_design_workflow.py](../../../../scripts/run/run_diagram_design_workflow.py)
- [.config/ci/\*](../../../../.config/ci)
- [tests/unit/scripts/\*](../../../../tests/unit/scripts)
- `docs/ssot/guides/reference/runbooks/09_JUSTFILE_AND_CI.md`

---

## Spec Delta

- Added/updated runbook guidance for local CI equivalents and hosted template generation.
- Updated CI template source of truth from shell-oriented template to Python-oriented template.

---

## Risks

- Local and hosted CI command drift if template sync is skipped.
- Environment differences (tools installed locally) may affect parity with hosted runners.

---

## Validation

- `python -m pytest tests/unit/scripts/test_run_ci_pipeline.py`
  `tests/unit/scripts/test_run_gitleaks_local.py`
  `tests/unit/scripts/test_run_mermaid_layout_compare.py`
  `tests/unit/scripts/test_run_diagram_design_workflow.py`
  `tests/unit/scripts/test_cleanup_branches_hook.py`
  `tests/unit/scripts/test_sync_ci_templates.py -q --no-cov`

- `pre-commit run doc-checks-fast --all-files`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Use `python -m scripts.sync.sync_ci_templates --target github,gitlab --force`
  to regenerate hosted CI files when templates change.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
