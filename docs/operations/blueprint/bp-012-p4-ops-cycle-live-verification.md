# P4 Ops-Cycle Live Verification

- **Status**: Frozen
- **Last Updated**: 2026-03-19

## Goal

Verify that the unified operations orchestrator `run_work_tracking_ops_cycle` can stably connect in a real local environment:

1. `reconcile` (command parameter: `--run-daily-reconcile`)
1. `stability_window`
1. `master_switch_snapshot`

And verify that `run_policy`'s optional `ops-cycle gate` can directly trigger the same pipeline.

______________________________________________________________________

## Direct Execution (Live)

Execution command (excerpt):

```powershell
python -m scripts.run.run_work_tracking_ops_cycle `
  --source-provider youtrack `
  --target-provider gitlab `
  --run-daily-reconcile `
  --run-stability-window `
  --run-master-switch-snapshot `
  --stability-required-runs 1 `
  --stability-max-allowed-drift 1000 `
  --stability-allow-non-ok-status `
  --snapshot-allow-unready `
  --snapshot-allow-drift `
  --run-id ops_cycle_live_20260319 `
  --output-json var/artifacts/work_tracking/ops_cycle/live.json
```

Result:

1. `status=pass`
1. `step_count=3`
1. `failed_count=0`

Evidence:

1. `var/artifacts/work_tracking/ops_cycle/live.json`
1. `var/artifacts/work_tracking/ops_cycle/archive/ops_cycle.ops_cycle_live_20260319.json`
1. `var/artifacts/work_tracking/ops_cycle/index.jsonl`

______________________________________________________________________

## Policy Gate Integration (Live)

After setting `DI_EFFECT_POLICY_WORK_TRACKING_OPS_CYCLE=true`, execute:

```powershell
python -m scripts.run.run_policy --mode fast --changed-only
```

Result:

1. `Run work-tracking ops cycle` step executed successfully
1. Policy overall passed (`Policy gates completed successfully`)

Evidence:

1. `var/artifacts/work_tracking/ops_cycle/policy.live.json`
1. `var/artifacts/work_tracking/ops_cycle/archive/policy.live/ops_cycle.20260319_032416.json`
1. `var/artifacts/work_tracking/ops_cycle/index.policy.live.jsonl`

______________________________________________________________________

## Conclusion

`ops-cycle` has completed "script entry + policy entry + evidence archival" trinity verification and can be directly integrated into
problem-triggered and risk-triggered execution pipelines.
