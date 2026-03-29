---
id: CHG-20260224-architecture-governance-round
status: accepted
owner: unassigned
date: 2026-02-24
summary: Add LikeC4 package and runtime models.
links:
  spec:
  decision:
ssot_refs: []
---

# Architecture Governance Round

---

## Summary

- Add LikeC4 package and runtime models.
- Add stdlib import-boundary enforcement.
- Add architecture graph and public API inventory runners.
- Add test impact mapping for script/tool changes.
- Extend pip-audit wrapper options for slow networks.
- Deduplicate changed-package Python target selection in policy gates.
- Centralize slash-path normalization for diff-driven checks.
- Ensure run_changed_tests applies repo PYTHONPATH before invoking run_tests.
- Default pip-audit cache directory and timeout for slow networks (cache dir auto-created).

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [.config/lint/python/import-linter.ini](../../../../.config/lint/python/import-linter.ini)
- [.config/ci/README.md](../../../../.config/ci/README.md)
- `.config/ci/test-impact-map.json`
- `scripts/_shared/_script_utils.py`
- [tools/likec4/models/di_effect_packages.c4](../../../../tools/likec4/models/di_effect_packages.c4)
- [tools/likec4/models/di_effect_runtime_path.c4](../../../../tools/likec4/models/di_effect_runtime_path.c4)
- [scripts/run/run_architecture_graphs.py](../../../../scripts/run/run_architecture_graphs.py)
- [scripts/run/run_public_api_inventory.py](../../../../scripts/run/run_public_api_inventory.py)
- [scripts/run/run_changed_tests.py](../../../../scripts/run/run_changed_tests.py)
- [scripts/run/run_markdown_format.py](../../../../scripts/run/run_markdown_format.py)
- [scripts/run/run_pip_audit.py](../../../../scripts/run/run_pip_audit.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [scripts/checks/check_diff_coverage.py](../../../../scripts/checks/check_diff_coverage.py)
- [scripts/checks/check_doc_size.py](../../../../scripts/checks/check_doc_size.py)
- [scripts/checks/check_spec_deltas.py](../../../../scripts/checks/check_spec_deltas.py)
- `docs/ssot/guides/reference/runbook-registry.md`

---

## Spec Delta

- None (tooling alignment with SSOT dependency plan).

---

## Risks

- Low: new checks may surface latent dependency/import drift.

---

## Validation

- `python -m scripts.run.run_import_linter`
- `python -m scripts.run.run_architecture_graphs`
- `python -m scripts.run.run_public_api_inventory`
- `python -m pytest tests/unit/di_effect_compat/test_pydantic_compat.py --no-cov`
- `python -m scripts.run.run_pip_audit --progress-spinner off`
- `python -m scripts.run.run_changed_tests --fast`
- `python -m scripts.run.run_tests`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
