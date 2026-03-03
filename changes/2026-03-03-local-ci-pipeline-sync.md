# Local CI Pipeline Sync

## Date

2026-03-03

---

## Summary

- Added a Python-based local CI entrypoint
  (`scripts.run.run_ci_pipeline`) to mirror hosted CI baseline checks.
- Updated Makefile and CI templates/docs to promote Python-first orchestration under `.config/ci/`.
- Extended script helpers and tests for gitleaks, diagram workflow, and CI template synchronization.

---

## Impacted Modules

- `scripts/run/run_ci_pipeline.py`
- `scripts/run/run_gitleaks_local.py`
- `scripts/run/run_mermaid_layout_compare.py`
- `scripts/run/run_diagram_design_workflow.py`
- `.config/ci/*`
- `tests/unit/scripts/*`
- `docs/ssot/guides/reference/runbooks/09_MAKEFILE_AND_CI.md`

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

## Migration Notes

- Use `python -m scripts.sync.sync_ci_templates --target github,gitlab --force`
  to regenerate hosted CI files when templates change.
