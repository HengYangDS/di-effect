---
id: CHG-20260307-temporal-governance-targeted-foundation-gates
status: accepted
owner: unassigned
date: 2026-03-07
summary: Replaced broad policy invocation in the Temporal governance shortest path rollout with targeted foundation governance checks.
links:
  spec:
  decision:
ssot_refs: []
---

# Temporal Governance Targeted Foundation Gates

---

## Summary

- Replaced broad policy invocation in the Temporal governance shortest path rollout with targeted
  governance checks.

- Kept strict Temporal-only guardrails while removing unrelated module-layout
  turbulence from rollout critical path.

- Foundation governance lane now enforces:

  - `check_temporal_runtime_governance`
  - `check_execution_boundary`
  - `check_spec_deltas`

- Updated unattended cycle runner to use the same targeted foundation gate sequence.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [justfile](../../../../justfile)
- [scripts/maintenance/run_temporal_governance_cycle.py](../../../../scripts/maintenance/run_temporal_governance_cycle.py)
- [tests/unit/scripts/test_run_temporal_governance_cycle.py](../../../../tests/unit/scripts/test_run_temporal_governance_cycle.py)

---

## Spec Delta

- Temporal governance shortest path rollout now uses explicit targeted governance checks instead of
  full policy gate fan-out.

---

## Risks

- None.

---

## Validation

- `just rollout-temporal-governance`
- `python -m scripts.maintenance.run_temporal_governance_cycle --profile unattended`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
