---
Status: stable
Date: 2026-04-14
---

# Problem-Triggered Operations and SLO (Non-Cadence Targets)

- **Status**: Archived
- **Last Updated**: 2026-03-24

Last Updated: 2026-03-20

## Purpose

The blueprint migration phase (P0-P8) is complete.

This file defines "problem-driven" operational constraints, not new periodic targets:

1. Which events trigger the acceptance pipeline.
1. Which commands must be executed after triggering.
1. How to stop the bleeding and roll back on failure.

---

## Trigger Conditions (Sole Entry Point)

Operational acceptance is executed only when any of the following occurs:

1. Master controller related changes: control-plane/GitLab projection layer, task adapter layer, or
   master lock logic modified.
1. Runtime related changes: runtime provider, workflow builder, or MCP profile selection logic
   modified.
1. Document governance related changes: DocOS batches, authoritative index, or residue cleanup rules
   modified.
1. Production anomalies: non-zero drift, master controller switch failure, or critical gate failure.

If not triggered, do not execute; no new weekly/monthly report targets are added.

---

## Post-Trigger Execution Matrix

### Code or Script Change Trigger

```powershell
di-effect docs check fast
di-effect policy run --mode fast --working-tree-scope
```

### Master Controller and Reconciliation Risk Trigger

```powershell
di-effect repo workflow reconcile `
  --source-provider control_plane `
  --target-provider gitlab `
  --allow-drift
di-effect repo workflow projection `
  --source-provider control_plane `
  --target-provider gitlab `
  --dry-run
```

### End-State Level Risk Trigger (High Risk or Anomaly Recurrence)

```powershell
di-effect repo workflow reconcile `
  --source-provider control_plane `
  --target-provider gitlab `
  --allow-drift
di-effect repo workflow projection `
  --source-provider control_plane `
  --target-provider gitlab `
  --dry-run
di-effect repo temporal cycle --profile unattended `
  --fast --keep-going --capture-checkpoints
```

---

## SLO and Blocking Thresholds

| Metric             | SLO    | Alert  | Block          |
| ------------------ | ------ | ------ | -------------- |
| ops-cycle pass     | >= 99% | < 99%  | < 95%          |
| stability drift    | 0      | > 0    | > 0 (block)    |
| master-switch fail | 0      | > 0    | > 0 (block)    |
| cutover fail       | 0      | > 0    | > 0 (block)    |
| doc/policy gate    | 100%   | 1 fail | 2 consec fails |

---

## Failure Mitigation and Rollback

### General Failure (P1/P2)

1. Immediately re-run the same command and preserve both old and new run-ids.
1. If still failing, record the blocker and switch to manual repair.

### Blocking Failure (P0)

1. Immediately pause subsequent release paths.
1. Roll back master controller configuration to the most recent stable provider.
1. Use the most recent checkpoint/handoff to recover context.
1. After fix, must re-run: `stability_window + master_switch_drill + cutover_stage_rollout`.

---

## Evidence and Audit Trail

1. Every triggered execution must output a JSON report and write to `archive/latest/index`.
1. Checkpoint/handoff must land in:

   - `var/evidence/rollout/checkpoints/`
   - `var/evidence/rollout/handoffs/`

1. Historical cadence documents are retained for the record only; they are no longer used as task
   planning inputs.

---

## Prohibited Actions

1. Writing "execute weekly/monthly" as a new target requirement is forbidden.
1. Substituting verbal conclusions for evidence files is forbidden.
1. Marking "skipped execution due to platform differences" as "passed real-machine acceptance" is
   forbidden.
1. Bypassing `ControlPlanePort`, DocOS, or policy gates to directly declare completion is forbidden.
