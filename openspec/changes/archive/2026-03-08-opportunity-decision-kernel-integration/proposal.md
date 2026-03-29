---
id: CHG-20260308-opportunity-decision-kernel-integration
status: accepted
owner: unassigned
date: 2026-03-08
summary: Added a shared workflow decision kernel for opportunity scoring and trace emission.
links:
  spec:
  decision:
ssot_refs: []
---

# Opportunity Decision Kernel Integration

---

## Summary

- Added a shared workflow decision kernel for opportunity scoring and trace emission.
- Integrated skill opportunity discovery with deterministic `utility` and
  `selection_trace` payloads while preserving rank behavior.

- Integrated refactor opportunity discovery with reusable utility scoring and
  principle-aware selection traces.

- Expanded refactor structural profile scope to include `examples/` and `tests/`
  so full framework surfaces participate in shared signal discovery.

- Integrated skill evolution task sync skip diagnostics with deterministic
  `filter_trace` and `utility_score`.

- Integrated refactor opportunity task sync with deterministic `utility_score`,
  `selection_trace`, and skipped-opportunity `filter_trace` diagnostics.

- Added policy gate `check_opportunity_discovery_scope` to enforce discovery
  coverage across `packages/scripts/tools/examples/tests`.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-tooling/src/di_effect_tooling/workflow/opportunity_decision.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/opportunity_decision.py)
- [scripts/maintenance/discover_skill_opportunities.py](../../../../scripts/maintenance/discover_skill_opportunities.py)
- [scripts/maintenance/discover_refactor_opportunities.py](../../../../scripts/maintenance/discover_refactor_opportunities.py)
- [scripts/maintenance/sync_skill_evolution_tasks.py](../../../../scripts/maintenance/sync_skill_evolution_tasks.py)
- [scripts/maintenance/sync_refactor_opportunity_tasks.py](../../../../scripts/maintenance/sync_refactor_opportunity_tasks.py)
- [scripts/checks/check_opportunity_discovery_scope.py](../../../../scripts/checks/check_opportunity_discovery_scope.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [tests/unit/di_effect_tooling/test_workflow_opportunity_decision.py](../../../../tests/unit/di_effect_tooling/test_workflow_opportunity_decision.py)
- [tests/unit/scripts/test_discover_skill_opportunities.py](../../../../tests/unit/scripts/test_discover_skill_opportunities.py)
- [tests/unit/scripts/test_discover_refactor_opportunities.py](../../../../tests/unit/scripts/test_discover_refactor_opportunities.py)
- [tests/unit/scripts/test_sync_skill_evolution_tasks.py](../../../../tests/unit/scripts/test_sync_skill_evolution_tasks.py)
- [tests/unit/scripts/test_sync_refactor_opportunity_tasks.py](../../../../tests/unit/scripts/test_sync_refactor_opportunity_tasks.py)
- [tests/unit/scripts/test_check_opportunity_discovery_scope.py](../../../../tests/unit/scripts/test_check_opportunity_discovery_scope.py)
- `tests/unit/scripts/test_run_policy.py`
- [docs/\_generated/quality_tooling_inventory.md](../../../../docs/_generated/quality_tooling_inventory.md)
- [var/reports/quality/quality_tooling_inventory.json](../../../../var/reports/quality/quality_tooling_inventory.json)

---

## Spec Delta

- Added shared public helpers:

  - `build_linear_utility`
  - `build_selection_trace`
  - `build_filter_trace`

- Skill opportunity items now include:

  - `utility`
  - `utility_score`
  - `selection_trace`

- Refactor opportunity items now include:

  - `utility`
  - `utility_score`
  - `selected_by`
  - `selection_trace`

- Refactor structural profile collection now includes:

  - `packages/`, `scripts/`, `tools/`, `skills/`, `examples/`, `tests/`

- Skill sync diagnostics now include:

  - `filter_trace` on skipped decisions
  - `utility_score` propagation to skipped/action records

- Refactor sync diagnostics now include:

  - `selection_trace` on planned actions
  - `filter_trace` on skipped opportunities
  - `utility_score` propagation to planned/action records

- Policy gate coverage now includes:

  - discovery-scope assertions for `packages/`, `scripts/`, `tools/`,
    `examples/`, and `tests/`

---

## Risks

- Low-to-medium risk: payload shape gains additive fields used by downstream tools.
- Ranking semantics remain stable; traces are explanatory and deterministic.
- Shared kernel docstrings are aligned with repo pydoclint policy to keep gate stability.

---

## Validation

- `python -m ruff check`
  `packages/di-effect-tooling/src/di_effect_tooling/workflow/opportunity_decision.py`
  `scripts/maintenance/discover_skill_opportunities.py`
  `scripts/maintenance/discover_refactor_opportunities.py`
  `scripts/maintenance/sync_skill_evolution_tasks.py`
  `scripts/maintenance/sync_refactor_opportunity_tasks.py`
  `scripts/checks/check_opportunity_discovery_scope.py`
  `tests/unit/di_effect_tooling/test_workflow_opportunity_decision.py`
  `tests/unit/scripts/test_discover_skill_opportunities.py`
  `tests/unit/scripts/test_discover_refactor_opportunities.py`
  `tests/unit/scripts/test_sync_skill_evolution_tasks.py`
  `tests/unit/scripts/test_sync_refactor_opportunity_tasks.py`
  `tests/unit/scripts/test_check_opportunity_discovery_scope.py`
  `tests/unit/scripts/test_run_policy.py`

- `python -m pytest --no-cov`
  `tests/unit/di_effect_tooling/test_workflow_opportunity_decision.py`
  `tests/unit/scripts/test_discover_skill_opportunities.py`
  `tests/unit/scripts/test_discover_refactor_opportunities.py`
  `tests/unit/scripts/test_sync_skill_evolution_tasks.py`
  `tests/unit/scripts/test_sync_refactor_opportunity_tasks.py`
  `tests/unit/scripts/test_check_opportunity_discovery_scope.py`
  `tests/unit/scripts/test_run_policy.py`

- `python -m scripts.generate.generate_quality_tool_inventory`
- `python -m scripts.run.run_policy --mode full`
- `DI_EFFECT_MODULE_LAYOUT_FULL=1 python scripts/checks/check_module_layout.py`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Downstream consumers can continue using prior fields.
- New trace and utility fields can be adopted incrementally for diagnostics and policy tuning.
- Verification refresh: 2026-03-08 policy gate iteration for spec-delta alignment.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
