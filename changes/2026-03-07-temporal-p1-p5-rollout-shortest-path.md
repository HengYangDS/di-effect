---
id: CHG-20260307-temporal-p1-p5-rollout-shortest-path
status: accepted
owner: unassigned
date: 2026-03-07
summary: Added explicit `just` entrypoints for Temporal-only shortest-path rollout from P1 to P5.
links:
  spec: 
  decision: 
ssot_refs: []
---

# Temporal Temporal governance shortest path Rollout Shortest Path

## Summary

- Added explicit `just` entrypoints for Temporal-only shortest-path rollout from P1 to P5.
- Ensured P1 governance always runs Temporal runtime governance check before policy gates.
- Added direct P2 resilience actions (recover + strict doctor) under Docker-first runtime control.
- Added direct P3 capacity lane to generate strict Temporal capacity report from runtime artifacts.
- Added direct P4 observability lane to capture runtime process inventory for all gate/runtime services.
- Added P5 unattended governance-cycle entrypoint for periodic continuous operation.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- `justfile`
- `tests/unit/scripts/test_capture_runtime_process_inventory.py`
- `tests/unit/scripts/test_generate_temporal_capacity_report.py`
- `tests/unit/scripts/test_run_temporal_governance_cycle.py`

---

## Spec Delta

- Rollout orchestration now has a canonical shortest path (`rollout-temporal-shortest-path`) aligned to
  Temporal-only runtime ownership and Docker-first execution boundary.
- Capacity and observability artifacts are promoted to first-class rollout outputs in P3/P4.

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
