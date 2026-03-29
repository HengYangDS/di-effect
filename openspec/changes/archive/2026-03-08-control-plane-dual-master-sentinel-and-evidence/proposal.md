---
id: CHG-20260308-control-plane-dual-master-sentinel-and-evidence
status: draft
owner: architecture-committee
date: 2026-03-08
summary: Add a dual-master sentinel policy gate and persist control-plane lock status in workflow evidence.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-007-provider-boundary-and-single-master-enforcement.md
ssot_refs:

  - docs/ssot/planning/02/09-provider-readiness-boundary-productionization-plan.md
  - docs/ssot/planning/02/10-authority-lock-gitlab-single-master-plan.md
  - docs/ssot/planning/02/11-provider-authority-acceptance-gate-catalog.md
---

# Control-Plane Dual-Master Sentinel And Evidence

---

## Summary

Add a dedicated policy check that rejects dual-master drift and wire its enforcement into
`run_policy`. Extend `run_agentic_workflow` summary payloads with explicit control-plane lock status
fields for recovery-grade evidence.

---

## Why

- Single-master invariants must be enforced at policy-gate level, not only in workflow preflight.
- Cross-dialog recovery requires lock-state evidence in summary artifacts.
- Adapter-only misuse must be detectable in unattended runs.

---

## Impacted Modules

- [scripts/checks/check_work_tracking_control_plane_lock.py](../../../../scripts/checks/check_work_tracking_control_plane_lock.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [scripts/run/run_agentic_workflow.py](../../../../scripts/run/run_agentic_workflow.py)
- [tests/unit/scripts/test_check_work_tracking_control_plane_lock.py](../../../../tests/unit/scripts/test_check_work_tracking_control_plane_lock.py)
- `tests/unit/scripts/test_run_policy.py`
- [tests/unit/scripts/test_run_agentic_workflow.py](../../../../tests/unit/scripts/test_run_agentic_workflow.py)

---

## Spec Delta

- Introduce a policy-level dual-master sentinel gate.
- Persist control-plane lock status fields in workflow summary schema.
- Strengthen runtime evidence for GitLab-first authority enforcement.

---

## Risks

- Sentinel can fail builds immediately if policy and runtime lock semantics diverge.
- Workflow summary schema changes may require downstream parser updates.

---

## Validation

- `pytest --no-cov -q tests/unit/scripts/test_check_work_tracking_control_plane_lock.py`
- `pytest --no-cov -q tests/unit/scripts/test_run_policy.py`
- `pytest --no-cov -q tests/unit/di_effect_cli/test_run_policy.py`
- `pytest --no-cov -q tests/unit/scripts/test_run_agentic_workflow.py`
- `python -m scripts.checks.check_spec_deltas`
- `python -m scripts.run.run_compliance_report`
- `python -m scripts.run.run_doc_checks_fast`

---

## Rollback

- Revert this change set as one unit.
- Remove the sentinel step from `run_policy`.
- Restore previous workflow summary payload shape.

---

## Migration Notes

- No runtime flags changed; this is stronger enforcement and richer evidence output.
- Downstream tooling should parse `work_provider_control_plane` from summary JSON.

---

## Evidence

- Policy gate output and targeted test logs in CI/local run artifacts.
