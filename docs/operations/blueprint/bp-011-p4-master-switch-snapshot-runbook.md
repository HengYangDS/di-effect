---
Status: stable
Date: 2026-04-14
---

# P4 Master Controller Switch Inspection Archive Runbook

- **Status**: Archived
- **Last Updated**: 2026-03-19

## Purpose

Upgrade `master-switch drill` from a one-time exercise to a triggerable, traceable inspection
pipeline.

Archived bundle:

- Controller-switch snapshot bundle, superseded by the current work-tracking sync leaf commands.

The archived bundle executed one controller-switch inspection and automatically wrote three types of
artifacts:

1. Archive report (named by `run_id`)
1. Latest stable path
1. Append-only JSONL historical index

---

## Standard Command

```powershell
di-effect repo workflow reconcile `
  --source-provider control_plane `
  --target-provider gitlab `
  --env-file .config/env/tools/.env.tools.local `
  --allow-drift
di-effect repo workflow projection `
  --source-provider control_plane `
  --target-provider gitlab `
  --env-file .config/env/tools/.env.tools.local `
  --dry-run `
  --responsible-agent-id controller-switch-snapshot
```

---

## Artifact Paths

Default paths:

1. Archive:

   ```text
   var/artifacts/work_tracking/master_switch_drill/archive/master_switch_drill.<run_id>.json
   ```

1. Latest: `var/artifacts/work_tracking/master_switch_drill/latest.json`
1. Index: `var/artifacts/work_tracking/master_switch_drill/index.jsonl`
1. Per-execution sub-step artifact directory:
   `var/artifacts/work_tracking/master_switch_drill/runs/<run_id>/`

---

## Determination Rules

Read the most recent entry from the index:

1. `status=pass` and `failed_count=0`: passed
1. `status=pass_with_drift`: can continue observing, but must not enter strict switch window
1. `status=blocked` or `failed_count>0`: blocked, enter regression fix

---

## Relationship with Existing Processes

1. The archived bundle captured controller-switch inspection evidence; current execution should use
   the concrete sync leaf commands instead of a bundle surface.
1. Can serve as a triggered job entry point or as a pre-check entry point before release/cutover.
1. Can be linked with stability window policy: first check snapshot threshold achievement, then
   check reconcile/stability gate.
