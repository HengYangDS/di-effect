---
id: CHG-20260305-section-governance-and-compat-gate-finalization
status: accepted
owner: unassigned
date: 2026-03-05
summary: Finalized full-repo section governance rollout for non-Markdown files under policy gates.
links:
  spec:
  decision:
ssot_refs: []
---

# Section Governance and Compat Gate Finalization

---

## Summary

- Finalized full-repo section governance rollout for non-Markdown files under policy gates.
- Aligned script module headers and helper visibility with `module_layout` schema in lifecycle tooling.
- Removed private alias re-export patterns in compat layer and restored direct public exports.
- Cleared strict gate blockers (`require_callable`, `ruff format`, mypy no-any/unused-ignore findings).

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/maintenance/autonomy_service_registry.py](../../../../scripts/maintenance/autonomy_service_registry.py)
- [scripts/maintenance/process_lifecycle.py](../../../../scripts/maintenance/process_lifecycle.py)
- [scripts/maintenance/manage_autonomy_service.py](../../../../scripts/maintenance/manage_autonomy_service.py)
- `scripts/maintenance/manage_local_scheduler.py`
- `scripts/maintenance/run_local_scheduler.py`
- [tests/unit/scripts/test_process_lifecycle.py](../../../../tests/unit/scripts/test_process_lifecycle.py)
- [packages/di-effect-compat/src/di_effect_compat/cache.py](../../../../packages/di-effect-compat/src/di_effect_compat/cache.py)
- [packages/di-effect-compat/src/di_effect_compat/metadata.py](../../../../packages/di-effect-compat/src/di_effect_compat/metadata.py)
- [packages/di-effect-compat/src/di_effect_compat/optional.py](../../../../packages/di-effect-compat/src/di_effect_compat/optional.py)
- [packages/di-effect-compat/src/di_effect_compat/dispatch.py](../../../../packages/di-effect-compat/src/di_effect_compat/dispatch.py)
- [packages/di-effect-cli/src/di_effect_cli/doctor/plugins.py](../../../../packages/di-effect-cli/src/di_effect_cli/doctor/plugins.py)
- [tests/unit/scripts/test_run_mypy.py](../../../../tests/unit/scripts/test_run_mypy.py)

---

## Spec Delta

- Script context modules now strictly use schema-recognized section headers
  (`Types and Constants`, `Helpers`) and enforce script-helper private naming.

- Lifecycle helpers now expose private script-scoped APIs
  (`_list_services`, `_pid_is_alive`) and downstream callers are updated accordingly.

- Compat modules export public symbols directly (no private alias re-export chain),
  preserving policy-compliant public API semantics.

- Plugin loading paths now use `require_callable` consistently instead of raw `callable(...)`.

---

## Risks

- Medium: private helper renaming in scripts can break out-of-policy external imports
  if consumers bypass supported entrypoints.

- Low: compat import fallback paths changed structurally but keep previous runtime behavior.

---

## Validation

- `DI_EFFECT_MODULE_LAYOUT_FULL=1 python -m scripts.checks.check_module_layout`
- `python -m pytest --no-cov tests/unit/scripts/test_check_py36_compat.py`
  `tests/unit/scripts/test_check_execution_boundary.py`
  `tests/unit/di_effect_tooling/test_config_layout_policy.py`
  `tests/unit/di_effect_tooling/test_execution_boundary_policy.py`
  `tests/unit/di_effect_tooling/test_format_selection.py`
  `tests/unit/di_effect_tooling/test_lint_gate_policy.py`

- `python -m pytest --no-cov tests/unit/scripts/test_process_lifecycle.py`
- `python -m mypy packages/di-effect-compat/src/di_effect_compat/cache.py`
  `packages/di-effect-compat/src/di_effect_compat/metadata.py`
  `packages/di-effect-compat/src/di_effect_compat/dispatch.py`
  `packages/di-effect-compat/src/di_effect_compat/optional.py`

- `python -m scripts.checks.check_require_callable`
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
