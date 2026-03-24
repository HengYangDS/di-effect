# Problem-Triggered Operations and SLO (Non-Cadence Targets)

- **Status**: Frozen
- **Last Updated**: 2026-03-24

Last Updated: 2026-03-20

______________________________________________________________________

## Purpose

The blueprint migration phase (P0-P8) is complete.

This file defines "problem-driven" operational constraints, not new periodic targets:

1. Which events trigger the acceptance pipeline.
1. Which commands must be executed after triggering.
1. How to stop the bleeding and roll back on failure.

______________________________________________________________________

______________________________________________________________________

## Trigger Conditions (Sole Entry Point)

Operational acceptance is executed only when any of the following occurs:

1. Master controller related changes: YouTrack/GitLab
   provider, task adapter layer, or master lock logic
   modified.
1. Runtime related changes: runtime provider, workflow
   builder, or MCP profile selection logic modified.
1. Document governance related changes: DocOS batches,
   authoritative index, or legacy cleanup rules modified.
1. Production anomalies: non-zero drift, master controller
   switch failure, or critical gate failure.

If not triggered, do not execute; no new weekly/monthly report targets are added.

______________________________________________________________________

______________________________________________________________________

## Post-Trigger Execution Matrix

### 1 Code or Script Change Trigger

````powershell
python -m scripts.run.run_doc_checks_fast
python -m scripts.run.run_policy --mode fast --changed-only
```text

### 2 Master Controller and Reconciliation Risk Trigger

```powershell
python -m scripts.run.run_work_tracking_cutover_dry_run \
  --stage plan --mirror-dry-run
python -m scripts.run.run_work_tracking_master_switch_drill \
  --mirror-dry-run --run-cutover-dry-run \
  --cutover-stage release
python -m scripts.run.run_work_tracking_dual_track_reconcile \
  --allow-drift
```text

### 3 End-State Level Risk Trigger (High Risk or Anomaly Recurrence)

```powershell
python -m scripts.run.run_work_tracking_ops_cycle \
  --run-master-switch-snapshot
python -m scripts.run.run_work_tracking_stability_window \
  --run-daily-reconcile --required-runs 5 \
  --max-allowed-drift 0 --require-ok-status
python -m scripts.maintenance.run_cutover_stage_rollout \
  --fast --keep-going --capture-checkpoints
```text

______________________________________________________________________

---

## SLO and Blocking Thresholds

| Metric             | SLO    | Alert  | Block          |
| ------------------ | ------ | ------ | -------------- |
| ops-cycle pass     | >= 99% | < 99%  | < 95%          |
| stability drift    | 0      | > 0    | > 0 (block)    |
| master-switch fail | 0      | > 0    | > 0 (block)    |
| cutover fail       | 0      | > 0    | > 0 (block)    |
| doc/policy gate    | 100%   | 1 fail | 2 consec fails |

______________________________________________________________________

---

## Failure Mitigation and Rollback

### 1 General Failure (P1/P2)

1. Immediately re-run the same command and preserve both old and new run-ids.
1. If still failing, record the blocker and switch to manual repair.

### 2 Blocking Failure (P0)

1. Immediately pause subsequent release paths.
1. Roll back master controller configuration to the most recent stable provider.
1. Use the most recent checkpoint/handoff to recover context.
1. After fix, must re-run:
   `stability_window + master_switch_drill + cutover_stage_rollout`.

______________________________________________________________________

---

## Evidence and Audit Trail

1. Every triggered execution must output a JSON report
   and write to `archive/latest/index`.
1. Checkpoint/handoff must land in:
   - `var/evidence/rollout/checkpoints/`
   - `var/evidence/rollout/handoffs/`
1. Historical cadence documents are retained for the
   record only; they are no longer used as task planning
   inputs.

______________________________________________________________________

---

## Prohibited Actions

1. Writing "execute weekly/monthly" as a new target
   requirement is forbidden.
1. Substituting verbal conclusions for evidence files
   is forbidden.
1. Marking "skipped execution due to platform
   differences" as "passed real-machine acceptance"
   is forbidden.
1. Bypassing `ControlPlanePort`, DocOS, or policy gates
   to directly declare completion is forbidden.
````
