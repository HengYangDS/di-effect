---
id: CHG-20260307-opportunity-telemetry-and-policy-runtime-kernels
status: accepted
owner: unassigned
date: 2026-03-07
summary: Added a shared telemetry parsing kernel for UTC timestamps, numeric coercion, and clamp logic.
links:
  spec:
  decision:
ssot_refs: []
---

# Opportunity Telemetry And Policy Runtime Kernels

---

## Summary

- Added a shared telemetry parsing kernel for UTC timestamps, numeric coercion, and clamp logic.
- Rewired multiple maintenance/runtime scripts to consume the telemetry kernel while preserving local
  private helper names as compatibility wrappers.

- Added a shared opportunity-trend kernel for score trend labeling and previous snapshot mapping.
- Added a shared policy runtime kernel for policy-step construction, step filtering, and step-level
  environment overrides.

- Rewired `run_policy` to consume the policy runtime kernel while keeping existing private API surface.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-tooling/src/di_effect_tooling/workflow/telemetry.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/telemetry.py)
- [packages/di-effect-tooling/src/di_effect_tooling/workflow/opportunity_trends.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/opportunity_trends.py)
- [packages/di-effect-tooling/src/di_effect_tooling/workflow/policy_runtime.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/policy_runtime.py)
- [scripts/maintenance/autonomous_evolve.py](../../../../scripts/maintenance/autonomous_evolve.py)
- [scripts/maintenance/discover_refactor_opportunities.py](../../../../scripts/maintenance/discover_refactor_opportunities.py)
- [scripts/maintenance/discover_skill_opportunities.py](../../../../scripts/maintenance/discover_skill_opportunities.py)
- [scripts/maintenance/sync_skill_evolution_tasks.py](../../../../scripts/maintenance/sync_skill_evolution_tasks.py)
- [scripts/maintenance/tune_skill_opportunity_weights.py](../../../../scripts/maintenance/tune_skill_opportunity_weights.py)
- [scripts/maintenance/tune_skill_sync_policy.py](../../../../scripts/maintenance/tune_skill_sync_policy.py)
- [scripts/run/run_agentic_workflow.py](../../../../scripts/run/run_agentic_workflow.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)

---

## Spec Delta

- Introduced shared public helpers in `di_effect_tooling.workflow.telemetry`:

  - `parse_utc_timestamp`
  - `parse_float`
  - `parse_float_or_default`
  - `parse_int`
  - `parse_int_or_default`
  - `clamp_float`

- Introduced shared public helpers in `di_effect_tooling.workflow.opportunity_trends`:

  - `build_previous_score_map`
  - `build_previous_item_map`
  - `apply_score_trends`

- Introduced shared public helpers in `di_effect_tooling.workflow.policy_runtime`:

  - `build_step`
  - `should_run_step`
  - `resolve_step_env`
  - `DEFAULT_FAST_STEP_ENV_OVERRIDES`

---

## Risks

- Low risk, behavior-preserving extraction.
- Script-local private helper names are intentionally retained to keep tests and monkeypatch points stable.

---

## Validation

- `python -m ruff check`
  `packages/di-effect-tooling/src/di_effect_tooling/workflow/telemetry.py`
  `packages/di-effect-tooling/src/di_effect_tooling/workflow/opportunity_trends.py`
  `packages/di-effect-tooling/src/di_effect_tooling/workflow/policy_runtime.py`
  `scripts/maintenance/discover_refactor_opportunities.py`
  `scripts/maintenance/discover_skill_opportunities.py`
  `scripts/maintenance/tune_skill_opportunity_weights.py`
  `scripts/maintenance/tune_skill_sync_policy.py`
  `scripts/maintenance/sync_skill_evolution_tasks.py`
  `scripts/maintenance/autonomous_evolve.py`
  `scripts/run/run_agentic_workflow.py`
  `scripts/run/run_policy.py`

- `python -m pytest --no-cov`
  `tests/unit/scripts/test_discover_refactor_opportunities.py`
  `tests/unit/scripts/test_discover_skill_opportunities.py`
  `tests/unit/scripts/test_tune_skill_opportunity_weights.py`
  `tests/unit/scripts/test_tune_skill_sync_policy.py`
  `tests/unit/scripts/test_autonomous_evolve.py`
  `tests/unit/scripts/test_run_agentic_workflow.py`
  `tests/unit/scripts/test_sync_skill_evolution_tasks.py`
  `tests/unit/scripts/test_run_policy.py`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- No migration required; CLI behavior and output contracts remain unchanged.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
