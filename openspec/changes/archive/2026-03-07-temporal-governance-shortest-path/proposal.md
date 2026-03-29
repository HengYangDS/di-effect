---
id: CHG-20260307-temporal-governance-shortest-path
status: accepted
owner: unassigned
date: 2026-03-07
summary: Added explicit Justfile entrypoints for Temporal-only shortest-path rollout across governance, resilience, capacity, observability, and unattended-cycle lanes.
links:
  spec:
  decision:
ssot_refs: []
---

# Temporal Governance Shortest Path Rollout

---

## Summary

- Added explicit Justfile entrypoints for Temporal-only shortest-path rollout across governance,
  resilience, capacity, observability, and unattended-cycle lanes.

- Ensured governance lane always runs Temporal runtime governance checks before policy gates.
- Added direct resilience actions (recover + strict doctor) under Docker-first runtime control.
- Added direct capacity lane to generate strict Temporal capacity reports from runtime artifacts.
- Added direct observability lane to capture runtime process inventory for all gate and runtime
  services.

- Added unattended governance-cycle entrypoint for periodic continuous operation.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [justfile](../../../../justfile)
- [tests/unit/scripts/test_capture_runtime_process_inventory.py](../../../../tests/unit/scripts/test_capture_runtime_process_inventory.py)
- [tests/unit/scripts/test_generate_temporal_capacity_report.py](../../../../tests/unit/scripts/test_generate_temporal_capacity_report.py)
- [tests/unit/scripts/test_run_temporal_governance_cycle.py](../../../../tests/unit/scripts/test_run_temporal_governance_cycle.py)

---

## Spec Delta

- Rollout orchestration now has a canonical shortest path
  (`rollout-temporal-shortest-path`) aligned to Temporal-only runtime ownership and Docker-first
  execution boundary.

- Capacity and observability artifacts are promoted to first-class rollout outputs.

---

## Risks

- None.

---

## Validation

- `python -m scripts.checks.check_execution_boundary`
- `python -m scripts.run.run_tests --no-coverage --no-report --pytest-args`
  `tests/unit/scripts/test_capture_runtime_process_inventory.py`
  `tests/unit/scripts/test_generate_temporal_capacity_report.py`
  `tests/unit/scripts/test_run_temporal_governance_cycle.py -q`

- `just rollout-temporal-governance` (policy + Temporal runtime governance gate)

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
