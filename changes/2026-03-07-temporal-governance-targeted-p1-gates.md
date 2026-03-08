# Temporal Governance Targeted P1 Gates

## Date

2026-03-07

---

## Summary

- Replaced P1 full-policy invocation in the Temporal Temporal governance shortest path rollout with targeted governance checks.
- Kept strict Temporal-only guardrails while removing unrelated module-layout
  turbulence from rollout critical path.
- P1 now enforces:
  - `check_temporal_runtime_governance`
  - `check_execution_boundary`
  - `check_spec_deltas`
- Updated unattended cycle runner to use the same targeted P1 gate sequence.

---

## Impacted Modules

- `justfile`
- `scripts/maintenance/run_temporal_governance_cycle.py`
- `tests/unit/scripts/test_run_temporal_governance_cycle.py`

---

## Spec Delta

- Temporal Temporal governance shortest path shortest-path rollout now uses explicit targeted governance
  checks instead of full policy gate fan-out.

---

## Risks

- None.

---

## Validation

- `just rollout-temporal-governance`
- `python -m scripts.maintenance.run_temporal_governance_cycle --profile unattended`

---

## Migration Notes

- None.
