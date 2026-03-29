---
id: CHG-20260307-script-public-alias-contract
status: accepted
owner: unassigned
date: 2026-03-07
summary: Aligned script helper exposure with module-layout intent by keeping helper defs private and exporting explicit public aliases.
links:
  spec:
  decision:
ssot_refs: []
---

# Script Public Alias Contract Alignment

---

## Summary

- Aligned script helper exposure with module-layout intent:
  private helper defs with explicit public alias exports.

- Removed script `Public API` section headers that conflicted with helper
  placement/order checks in script contexts.

- Updated opportunity-engine hardening autofix so it appends aliases only,
  avoiding section-order regressions.

- Aligned tooling policy modules to strict library layout and module-state
  constraints, including mypy-safe global symbol declarations.

- Removed a nested-if Ruff violation in path-resolution wrapper scanning logic
  to keep full policy lint gates deterministic.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/maintenance/opportunity_engine.py](../../../../scripts/maintenance/opportunity_engine.py)
- [scripts/run/doc_checks_plan.py](../../../../scripts/run/doc_checks_plan.py)
- [scripts/maintenance/harden_collaboration.py](../../../../scripts/maintenance/harden_collaboration.py)
- [scripts/generate/generate_completions.py](../../../../scripts/generate/generate_completions.py)
- [scripts/maintenance/autonomy_service_registry.py](../../../../scripts/maintenance/autonomy_service_registry.py)
- [scripts/checks/check_policy_ssot_guard.py](../../../../scripts/checks/check_policy_ssot_guard.py)
- [scripts/checks/check_path_resolution_wrappers.py](../../../../scripts/checks/check_path_resolution_wrappers.py)
- [packages/di-effect-tooling/src/di_effect_tooling/format/policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/format/policy.py)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/\*\_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo)

---

## Spec Delta

- Script modules now standardize on `def _private(...)` plus
  `public_name = _private` aliases for compatibility and policy compliance.

- Autofix contract for opportunity engine rewrites enforces alias presence
  without introducing section headers.

- Tooling policy modules now use explicit module-state execution blocks and
  declared global symbols to satisfy strict layout and typing gates.

---

## Risks

- External monkeypatch points that relied on section marker comments may no
  longer find those labels.

- Behavioral API compatibility is preserved through stable alias names.

---

## Validation

- `python -m pytest -o addopts="" tests/unit/scripts/test_opportunity_engine.py`
  `tests/unit/scripts/test_run_doc_checks_fast.py`
  `tests/unit/scripts/test_doc_checks_mermaid_command.py`
  `tests/unit/scripts/test_harden_collaboration.py`
  `tests/unit/scripts/test_manage_autonomy_service.py`

- `DI_EFFECT_MODULE_LAYOUT_FULL=1 python scripts/checks/check_module_layout.py`
- `python -m ruff check scripts/checks/check_path_resolution_wrappers.py`
- `python -m scripts.run.run_policy --mode full`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- No runtime migration required; import/call contracts remain unchanged at public names.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
