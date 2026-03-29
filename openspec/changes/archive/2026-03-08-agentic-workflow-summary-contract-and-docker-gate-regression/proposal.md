---
id: CHG-20260308-agentic-workflow-summary-contract-and-docker-gate-regression
status: draft
owner: architecture-committee
date: 2026-03-08
summary: Add workflow summary contract gate and docker-gate regression tests for control-plane enforcement flow.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-007-provider-boundary-and-single-master-enforcement.md
ssot_refs:

  - docs/ssot/planning/02/10-authority-lock-gitlab-single-master-plan.md
  - docs/ssot/planning/02/11-provider-authority-acceptance-gate-catalog.md
---

# Agentic Workflow Summary Contract And Docker Gate Regression

---

## Summary

Add a dedicated summary-contract check for `agentic-workflow-summary.json` and wire it into
`run_policy`. Extend CI pipeline tests to lock Docker-first gate behavior for local runs.

---

## Why

- Control-plane lock evidence is only useful if downstream shape remains stable.
- Docker-first boundary must stay enforced in local developer entrypoints.
- Batch unattended flow needs policy-level contract validation, not ad hoc parser assumptions.

---

## Impacted Modules

- [scripts/checks/check_agentic_workflow_summary_contract.py](../../../../scripts/checks/check_agentic_workflow_summary_contract.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [tests/unit/scripts/test_check_agentic_workflow_summary_contract.py](../../../../tests/unit/scripts/test_check_agentic_workflow_summary_contract.py)
- `tests/unit/scripts/test_run_policy.py`
- [tests/unit/scripts/test_run_ci_pipeline.py](../../../../tests/unit/scripts/test_run_ci_pipeline.py)
- `docs/ssot/planning/02/10-authority-lock-gitlab-single-master-plan.md`
- `docs/ssot/planning/02/11-provider-authority-acceptance-gate-catalog.md`

---

## Spec Delta

- Add policy gate for workflow summary contract validation.
- Enforce schema stability for `work_provider_control_plane` payload in evidence files.
- Add Docker-gate regression tests for host-reject, container-marker allow, and break-glass allow.

---

## Risks

- Older/malformed summary artifacts can fail policy until regenerated or cleaned.
- Additional gate increases strictness in fast/local policy runs.

---

## Validation

- `pytest --no-cov -q tests/unit/scripts/test_check_agentic_workflow_summary_contract.py`
- `pytest --no-cov -q tests/unit/scripts/test_run_policy.py`
- `pytest --no-cov -q tests/unit/scripts/test_run_ci_pipeline.py`
- `python -m scripts.checks.check_spec_deltas`
- `python -m scripts.run.run_compliance_report`
- `python -m scripts.run.run_doc_checks_fast`

---

## Rollback

- Revert this change set as one unit.
- Remove the summary contract step from `run_policy`.

---

## Migration Notes

- No CLI flag changes.
- Workflow summary consumers can rely on the control-plane object shape being policy-gated.

---

## Evidence

- Unit-test output and policy/doc gate outputs in local CI evidence.
