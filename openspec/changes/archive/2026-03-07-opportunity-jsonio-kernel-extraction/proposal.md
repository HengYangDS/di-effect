---
id: CHG-20260307-opportunity-jsonio-kernel-extraction
status: accepted
owner: unassigned
date: 2026-03-07
summary: Added reusable workflow JSON IO helpers for safe object loading, JSONL row loading, and canonical UTC timestamp emission.
links:
  spec:
  decision:
ssot_refs: []
---

# Opportunity JSON IO Kernel Extraction

---

## Summary

- Added reusable workflow JSON IO helpers for safe object loading, JSONL row loading,
  and canonical UTC timestamp emission.

- Rewired high-churn opportunity scripts to consume shared helpers while preserving
  local function names and behavior contracts.

- Reduced duplicated telemetry parsing logic across refactor/skill opportunity flows.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-tooling/src/di_effect_tooling/workflow/jsonio.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/jsonio.py)
- [scripts/maintenance/discover_refactor_opportunities.py](../../../../scripts/maintenance/discover_refactor_opportunities.py)
- [scripts/maintenance/discover_skill_opportunities.py](../../../../scripts/maintenance/discover_skill_opportunities.py)
- [scripts/maintenance/tune_skill_opportunity_weights.py](../../../../scripts/maintenance/tune_skill_opportunity_weights.py)
- [scripts/maintenance/tune_skill_sync_policy.py](../../../../scripts/maintenance/tune_skill_sync_policy.py)

---

## Spec Delta

- Introduced shared public helpers:

  - `load_json_object`
  - `load_jsonl_objects`
  - `utc_now_timestamp`

- Opportunity discovery/tuning scripts now delegate JSON/JSONL/UTC timestamp
  primitives to `di_effect_tooling.workflow.jsonio`.

---

## Risks

- Low risk, behavior-preserving refactor.
- Existing script-level private helpers are kept as wrappers for compatibility.

---

## Validation

- `python -m ruff check packages/di-effect-tooling/src/di_effect_tooling/workflow/jsonio.py`
  `scripts/maintenance/discover_refactor_opportunities.py`
  `scripts/maintenance/discover_skill_opportunities.py`
  `scripts/maintenance/tune_skill_opportunity_weights.py`
  `scripts/maintenance/tune_skill_sync_policy.py`

- `python -m pytest --no-cov`
  `tests/unit/scripts/test_discover_refactor_opportunities.py`
  `tests/unit/scripts/test_discover_skill_opportunities.py`
  `tests/unit/scripts/test_tune_skill_opportunity_weights.py`
  `tests/unit/scripts/test_tune_skill_sync_policy.py`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- No migration required; CLI and report contracts remain unchanged.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
