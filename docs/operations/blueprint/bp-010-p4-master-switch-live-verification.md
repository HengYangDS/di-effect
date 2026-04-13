# P4 Master Controller Switch Live Verification Record

- **Status**: Frozen
- **Last Updated**: 2026-03-20

## Purpose

Advance P4 from "script capability available" to "real credentials + real pathways + gate integration runnable."

Verification scope:

1. Direct execution of `run_work_tracking_master_switch_drill` (forward + rollback)
1. Execution of `run_work_tracking_master_switch_drill` in bundle mode (with pre/post cutover dry-run)
1. Enable `master-switch` optional gate in `run_policy` and execute fast changed-only

______________________________________________________________________

## Execution Commands and Results

### Direct Live Drill

```powershell
python -m scripts.run.run_work_tracking_master_switch_drill `
  --primary-provider youtrack `
  --secondary-provider gitlab `
  --env-file .config/env/tools/.env.tools.local `
  --allow-drift `
  --continue-on-failure `
  --output-json var/artifacts/work_tracking/master_switch_drill/switch_youtrack.live.json
```

Result: `status=pass`, `failed=0`, `step_count=6`

### Bundle Live Drill (With Pre/Post Cutover)

```powershell
python -m scripts.run.run_work_tracking_master_switch_drill `
  --primary-provider youtrack `
  --secondary-provider gitlab `
  --env-file .config/env/tools/.env.tools.local `
  --allow-drift `
  --continue-on-failure `
  --run-cutover-dry-run `
  --cutover-check-live `
  --output-json var/artifacts/work_tracking/master_switch_drill/switch_youtrack.bundle.live.json
```

Result: `status=pass`, `failed=0`, `step_count=8`

### Policy Gate Integration Verification

```powershell
$env:DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH='true'
$env:DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_PRIMARY_PROVIDER='youtrack'
$env:DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_SECONDARY_PROVIDER='gitlab'
$env:DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_REQUIRE_READY='true'
$env:DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_ALLOW_DRIFT='true'
$env:DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_CONTINUE_ON_FAILURE='true'
$env:DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_RUN_CUTOVER_DRY_RUN='false'
$env:DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_ENV_FILE='.config/env/tools/.env.tools.local'
$env:DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_NO_ENV_FILE='false'
$env:DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_USE_MCP_AUTH_FALLBACK='true'
$env:DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_OUTPUT_JSON='var/artifacts/work_tracking/master_switch_drill/switch_youtrack/policy.live.json'
python -m scripts.run.run_policy --mode fast --changed-only
```

Result: `run_policy` passed, and `master-switch` gate execution result was `pass`

### W3 Batch Live Bundle Re-verification (2026-03-20)

```powershell
python -m scripts.run.run_work_tracking_master_switch_drill `
  --primary-provider youtrack `
  --secondary-provider gitlab `
  --require-ready `
  --allow-drift `
  --continue-on-failure `
  --run-cutover-dry-run `
  --cutover-profile agentic-team `
  --cutover-stage plan `
  --cutover-no-check-live `
  --cutover-strict-readiness `
  --output-json var/artifacts/work_tracking/master_switch_drill/live.w3.json `
  --artifact-dir var/artifacts/work_tracking/master_switch_drill/runs/live_w3
```

Result: `status=pass`, `failed=0`, `step_count=8`

______________________________________________________________________

## Artifact Locations

1. `var/artifacts/work_tracking/master_switch_drill/switch_youtrack.live.json`
1. `var/artifacts/work_tracking/master_switch_drill/switch_youtrack.bundle.live.json`
1. `var/artifacts/work_tracking/master_switch_drill/switch_youtrack/policy.live.json`
1. `var/artifacts/work_tracking/master_switch_drill/live.w3.json`
1. `var/artifacts/work_tracking/master_switch_drill/runs/live_w3/cutover_dry_run.pre.json`
1. `var/artifacts/work_tracking/master_switch_drill/runs/live_w3/cutover_dry_run.post.json`
1. `var/evidence/rollout/checkpoints/20260319T174441Z-local-first-decoupling-w3-master-switch.json`
1. `var/evidence/rollout/handoffs/20260319T174441Z-local-first-decoupling-w3-master-switch.md`
1. `var/artifacts/work_tracking/master_switch_drill/dual_track_reconcile.forward.json`
1. `var/artifacts/work_tracking/master_switch_drill/dual_track_reconcile.rollback.json`
1. `var/artifacts/work_tracking/master_switch_drill/state_mirror.forward.json`
1. `var/artifacts/work_tracking/master_switch_drill/state_mirror.rollback.json`
1. `var/artifacts/work_tracking/master_switch_drill/cutover_dry_run.pre.json`
1. `var/artifacts/work_tracking/master_switch_drill/cutover_dry_run.post.json`

______________________________________________________________________

## Key Observations

1. Both `youtrack` and `gitlab` reached `ready=yes`; master controller and adapter credentials are ready.
1. Forward/rollback bidirectional `dual_track_reconcile` both show `drift_count=0`.
1. `state_mirror` dry-run produced no failed actions (`failed_actions=0`).
1. Policy gate can stably trigger the `master-switch` gate and pass in fast mode.

______________________________________________________________________

## Next Steps

1. Incorporate into `control_plane_risk` and `high_risk_or_regression` trigger pipelines
   as "one-click acceptance on problem trigger" rather than periodic tasks.
1. Continue converging execution entry points: prefer scheduling through `run_problem_triggered_acceptance`;
   direct single-script execution retained only as a migration-period compatibility path.
1. After the migration window closes, delete manually assembled command examples marked as deprecated in documents.
