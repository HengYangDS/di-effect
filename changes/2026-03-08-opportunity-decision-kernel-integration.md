# Opportunity Decision Kernel Integration

## Date

2026-03-08

---

## Summary

- Added a shared workflow decision kernel for opportunity scoring and trace emission.
- Integrated skill opportunity discovery with deterministic `utility` and
  `selection_trace` payloads while preserving rank behavior.
- Integrated refactor opportunity discovery with reusable utility scoring and
  principle-aware selection traces.
- Integrated skill evolution task sync skip diagnostics with deterministic
  `filter_trace` and `utility_score`.

---

## Impacted Modules

- `packages/di-effect-tooling/src/di_effect_tooling/workflow/opportunity_decision.py`
- `scripts/maintenance/discover_skill_opportunities.py`
- `scripts/maintenance/discover_refactor_opportunities.py`
- `scripts/maintenance/sync_skill_evolution_tasks.py`
- `tests/unit/di_effect_tooling/test_workflow_opportunity_decision.py`
- `tests/unit/scripts/test_discover_skill_opportunities.py`
- `tests/unit/scripts/test_discover_refactor_opportunities.py`
- `tests/unit/scripts/test_sync_skill_evolution_tasks.py`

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
- Skill sync diagnostics now include:
  - `filter_trace` on skipped decisions
  - `utility_score` propagation to skipped/action records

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
  `tests/unit/di_effect_tooling/test_workflow_opportunity_decision.py`
  `tests/unit/scripts/test_discover_skill_opportunities.py`
  `tests/unit/scripts/test_discover_refactor_opportunities.py`
  `tests/unit/scripts/test_sync_skill_evolution_tasks.py`
- `python -m pytest --no-cov`
  `tests/unit/di_effect_tooling/test_workflow_opportunity_decision.py`
  `tests/unit/scripts/test_discover_skill_opportunities.py`
  `tests/unit/scripts/test_discover_refactor_opportunities.py`
  `tests/unit/scripts/test_sync_skill_evolution_tasks.py`
- `DI_EFFECT_MODULE_LAYOUT_FULL=1 python scripts/checks/check_module_layout.py`

---

## Migration Notes

- Downstream consumers can continue using legacy fields.
- New trace and utility fields can be adopted incrementally for diagnostics and policy tuning.
- Verification refresh: 2026-03-08 policy gate iteration for spec-delta alignment.
