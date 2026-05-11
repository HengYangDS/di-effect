---
Status: stable
Date: 2026-04-14
---

# P4 Ops-Cycle Live Verification

- **Status**: Archived
- **Last Updated**: 2026-03-19

## Goal

Verify that the archived operations bundle could stably connect in a real local environment:

1. `reconcile` (command parameter: `--run-daily-reconcile`)
1. `stability_window`
1. `master_switch_snapshot`

And verify that `di-effect policy run`'s optional `ops-cycle gate` can directly trigger the same
pipeline.

---

## Direct Execution (Live)

Execution command (excerpt):

```powershell
di-effect repo workflow reconcile `
  --source-provider control_plane `
  --target-provider gitlab `
  --allow-drift `
  --output-json var/artifacts/work_tracking/daily/reconcile.live.json
di-effect repo workflow projection `
  --source-provider control_plane `
  --target-provider gitlab `
  --dry-run `
  --output-json var/artifacts/work_tracking/daily/projection.live.json
```

Result:

1. `status=pass`
1. `step_count=3`
1. `failed_count=0`

Evidence:

1. `var/artifacts/work_tracking/ops_cycle/live.json`
1. Path:

   ```text
   var/artifacts/work_tracking/ops_cycle/archive/ops_cycle.ops_cycle_live_20260319.json
   ```

1. `var/artifacts/work_tracking/ops_cycle/index.jsonl`

---

## Policy Gate Integration (Live)

After setting `DI_EFFECT_POLICY_WORK_TRACKING_OPS_CYCLE=true`, execute:

```powershell
di-effect policy run --mode fast --working-tree-scope
```

Result:

1. `Run work-tracking ops cycle` step executed successfully
1. Policy overall passed (`Policy gates completed successfully`)

Evidence:

1. `var/artifacts/work_tracking/ops_cycle/policy.live.json`
1. Path:

   ```text
   var/artifacts/work_tracking/ops_cycle/archive/policy.live/ops_cycle.20260319_032416.json
   ```

1. `var/artifacts/work_tracking/ops_cycle/index.policy.live.jsonl`

---

## Conclusion

`ops-cycle` has completed "script entry + policy entry + evidence archival" trinity verification and
can be directly integrated into problem-triggered and risk-triggered execution pipelines.
