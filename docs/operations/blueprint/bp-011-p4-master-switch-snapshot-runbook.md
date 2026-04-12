# P4 Master Controller Switch Inspection Archive Runbook

- **Status**: Frozen
- **Last Updated**: 2026-03-19

## Purpose

Upgrade `master-switch drill` from a one-time exercise to a triggerable, traceable inspection pipeline.

New script:

- `python -m scripts.run.run_work_tracking_master_switch_snapshot`

This script executes one `run_work_tracking_master_switch_drill` and automatically writes three types of artifacts:

1. Archive report (named by `run_id`)
1. Latest stable path
1. Append-only JSONL historical index

______________________________________________________________________

## Standard Command

```powershell
python -m scripts.run.run_work_tracking_master_switch_snapshot `
  --primary-provider youtrack `
  --secondary-provider gitlab `
  --env-file .config/env/tools/.env.tools.local `
  --allow-drift `
  --continue-on-failure `
  --run-id switch_snapshot_20260319 `
  --run-cutover-dry-run `
  --cutover-check-live
```

______________________________________________________________________

## Artifact Paths

Default paths:

1. Archive: `var/artifacts/work_tracking/master_switch_drill/archive/master_switch_drill.<run_id>.json`
1. Latest: `var/artifacts/work_tracking/master_switch_drill/latest.json`
1. Index: `var/artifacts/work_tracking/master_switch_drill/index.jsonl`
1. Per-execution sub-step artifact directory: `var/artifacts/work_tracking/master_switch_drill/runs/<run_id>/`

______________________________________________________________________

## Determination Rules

Read the most recent entry from the index:

1. `status=pass` and `failed_count=0`: passed
1. `status=pass_with_drift`: can continue observing, but must not enter strict switch window
1. `status=blocked` or `failed_count>0`: blocked, enter regression fix

______________________________________________________________________

## Relationship with Existing Processes

1. This script is an archival wrapper around `run_work_tracking_master_switch_drill`; it does not replace its capabilities.
1. Can serve as a triggered job entry point or as a pre-check entry point before release/cutover.
1. Can be linked with stability window policy: first check snapshot threshold achievement, then check reconcile/stability gate.
