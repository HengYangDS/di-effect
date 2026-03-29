---
id: CHG-20260310-specfact-drift-gitlab-sync-and-closeout-pilot
status: draft
owner: architecture-committee
date: 2026-03-10
summary: Add SpecFact drift-to-GitLab sync lane with owner/SLA mapping and publish operational closeout pilot checklist with dry-run evidence contract.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - docs/ssot/planning/02/06-unattended-execution-full-roadmap.md
  - docs/ssot/planning/02/12-cutover-stage-orchestration-protocol.md
  - docs/ssot/planning/02/15-operational-closeout-pilot-checklist-and-dry-run.md
---

# SpecFact Drift GitLab Sync And Closeout Pilot

---

## Summary

Implemented a deterministic sync lane that converts SpecFact drift findings into GitLab issue
actions (create/update/close) with owner and SLA labels, and wired this lane into `drift_control`.
Added a dedicated operational closeout pilot checklist document for dry-run closure evidence.

---

## Why

`drift_control` previously validated structural gates but did not operationalize remediation
ownership. The new sync lane closes this gap by binding drift findings to accountable issue tracking
artifacts.

---

## Impacted Modules

- `scripts/maintenance/sync_specfact_drift_gitlab.py`
- [scripts/maintenance/run_cutover_stage_rollout.py](../../../../scripts/maintenance/run_cutover_stage_rollout.py)
- `tests/unit/scripts/test_sync_specfact_drift_gitlab.py`
- [tests/unit/scripts/test_run_cutover_stage_rollout.py](../../../../tests/unit/scripts/test_run_cutover_stage_rollout.py)
- `docs/ssot/planning/02/01-enterprise-agentic-platform-cutover-playbook.md`
- `docs/ssot/planning/02/06-unattended-execution-full-roadmap.md`
- `docs/ssot/planning/02/12-cutover-stage-orchestration-protocol.md`
- `docs/ssot/planning/02/15-operational-closeout-pilot-checklist-and-dry-run.md`

---

## Spec Delta

1. Add SpecFact drift sync script with:

   - report normalization,
   - owner/SLA mapping,
   - idempotent issue marker,
   - dry-run and apply modes.

1. Add `specfact drift issue sync lane` to cutover stage `drift_control`.
1. Publish closeout pilot checklist and dry-run evidence contract.

---

## Risks

- If GitLab credentials are missing, apply mode cannot run.
- If SpecFact is marked required and drift report is missing, lane fails by design.

---

## Validation

- `ruff check scripts/maintenance/sync_specfact_drift_gitlab.py scripts/maintenance/run_cutover_stage_rollout.py tests/unit/scripts/test_sync_specfact_drift_gitlab.py tests/unit/scripts/test_run_cutover_stage_rollout.py`
- `pytest -q --no-cov tests/unit/scripts/test_sync_specfact_drift_gitlab.py tests/unit/scripts/test_run_cutover_stage_rollout.py`
- `python -m scripts.maintenance.sync_specfact_drift_gitlab`
- `python -m scripts.maintenance.run_cutover_stage_rollout --fast --keep-going --capture-checkpoints`

---

## Rollback

Revert this change set as one unit to remove the drift sync lane and related planning docs.

---

## Migration Notes

No compatibility layer is introduced. Drift ownership sync is now an explicit cutover-stage contract
lane.

---

## Evidence

- Dry-run drift sync report: `var/artifacts/specfact/drift_issue_sync.json`
- Cutover-stage dry-run report: `var/artifacts/autonomy/cutover_stage_rollout_report.json`
