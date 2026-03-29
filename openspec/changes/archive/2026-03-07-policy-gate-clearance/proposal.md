---
id: CHG-20260307-policy-gate-clearance
status: accepted
owner: unassigned
date: 2026-03-07
summary: Cleared repository-wide Ruff lint debt that blocked `run_policy --mode full`.
links:
  spec:
  decision:
ssot_refs: []
---

# Policy Gate Clearance Sweep

---

## Summary

- Cleared repository-wide Ruff lint debt that blocked `run_policy --mode full`.
- Fixed module-layout regressions introduced during lint autofix:
  import-time side-effect expressions and divider spacing/section structure drift.

- Kept policy-loading behavior stable while making layout-compliant module state explicit.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [pyproject.toml](../../../../pyproject.toml)
- [packages/di-effect-tooling/src/di_effect_tooling/mcp/cli.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/cli.py)
- [packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/assembly.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/assembly.py)
- [packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/config.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/config.py)
- [packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/smoke.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/smoke.py)
- [packages/di-effect-tooling/src/di_effect_tooling/packaging/pyproject_layout.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/packaging/pyproject_layout.py)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/diff_coverage_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/diff_coverage_policy.py)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/doc_registry_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/doc_registry_policy.py)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/doc_uniqueness_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/doc_uniqueness_policy.py)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/internal_imports_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/internal_imports_policy.py)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/package_build_targets_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/package_build_targets_policy.py)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/python_ast_scan.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/python_ast_scan.py)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/root_artifacts_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/root_artifacts_policy.py)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/spec_deltas_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/spec_deltas_policy.py)
- [scripts/maintenance/assess_temporal_migration.py](../../../../scripts/maintenance/assess_temporal_migration.py)
- [scripts/maintenance/manage_autonomy_runtime.py](../../../../scripts/maintenance/manage_autonomy_runtime.py)

---

## Spec Delta

- Governance/quality gate behavior unchanged.
- This update is implementation and policy-enforcement debt cleanup only.

---

## Risks

- None.

---

## Validation

- `python -m ruff check packages scripts tests`
- `python scripts/checks/check_module_layout.py --changed-only --no-cache`
- `python -m scripts.run.run_policy --mode full`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
