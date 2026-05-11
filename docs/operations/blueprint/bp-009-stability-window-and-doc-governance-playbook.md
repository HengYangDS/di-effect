---
Status: stable
Date: 2026-04-14
---

# P2/P3 Landing Playbook (Stability Window + Deep Doc Governance)

- **Status**: Archived
- **Last Updated**: 2026-03-20

## Goal

Upgrade the one-time "control-plane single-master switch passed" milestone into a durable operating
capability:

1. P2: validate stable `control_plane -> gitlab` reconciliation within the stability window
   (`drift_count=0`).
1. P3: turn the boundaries among OpenSpec, the repository-native drift gate, and DocOS into an
   executable operating playbook, while cleaning up mixed terminology and document conflicts.

---

## P2 Stability Window Playbook

Archived executor:

- Stability-window bundle, superseded by current work-tracking sync leaf commands.

The executor performs three actions:

1. Optionally runs the current reconciliation leaf first. This is command capability only, not a
   recurring cadence target.
1. Reads the latest `N` reconciliation results from `reconcile_daily/index.jsonl`.
1. Emits a `pass` or `blocked` decision and archives a stability-window report.

Default key parameters:

1. `--required-runs 5`
1. `--max-allowed-drift 0`
1. `--require-ok-status`
1. `--run-daily-reconcile`

Outputs:

1. latest: `var/artifacts/work_tracking/stability_window/latest.json`
1. archive: `var/artifacts/work_tracking/stability_window/archive/stability_window.<run_id>.json`
1. index: `var/artifacts/work_tracking/stability_window/index.jsonl`

Trigger rules:

1. Run immediately after any primary-provider switch, adapter-layer change, or policy update.
1. `summary.status` must be `pass`, and the `required_runs` threshold must be satisfied.
1. If any window is `blocked`, keep the evidence and move directly into regression repair.

Optional policy-gate integration:

1. `DI_EFFECT_POLICY_WORK_TRACKING_STABILITY_WINDOW=true`
1. `DI_EFFECT_POLICY_WORK_TRACKING_STABILITY_REQUIRED_RUNS=5`
1. `DI_EFFECT_POLICY_WORK_TRACKING_STABILITY_MAX_ALLOWED_DRIFT=0`
1. `DI_EFFECT_POLICY_WORK_TRACKING_STABILITY_REQUIRE_OK_STATUS=true`
1. `DI_EFFECT_POLICY_WORK_TRACKING_STABILITY_RUN_DAILY=false`
1. `DI_EFFECT_POLICY_WORK_TRACKING_STABILITY_DAILY_EXIT_ON_DRIFT=false`
1. Environment:

   ```shell
   DI_EFFECT_POLICY_WORK_TRACKING_STABILITY_DAILY_INDEX=var/artifacts/work_tracking/daily_reconcile/switch_control_plane/index.jsonl
   ```

1. Environment:

   ```shell
   DI_EFFECT_POLICY_WORK_TRACKING_STABILITY_OUTPUT_JSON=var/artifacts/work_tracking/stability_window/switch_control_plane/policy.json
   ```

Optional cutover-stage integration:

1. `DI_EFFECT_CUTOVER_STAGE_STABILITY_WINDOW=true`
1. `DI_EFFECT_CUTOVER_STAGE_STABILITY_REQUIRED_RUNS=5`
1. `DI_EFFECT_CUTOVER_STAGE_STABILITY_MAX_ALLOWED_DRIFT=0`
1. `DI_EFFECT_CUTOVER_STAGE_STABILITY_REQUIRE_OK_STATUS=true`
1. `DI_EFFECT_CUTOVER_STAGE_STABILITY_RUN_DAILY=false`
1. `DI_EFFECT_CUTOVER_STAGE_STABILITY_DAILY_EXIT_ON_DRIFT=false`
1. Environment:

   ```shell
   DI_EFFECT_CUTOVER_STAGE_STABILITY_DAILY_INDEX=var/artifacts/work_tracking/daily_reconcile/switch_control_plane/index.jsonl
   ```

1. Environment:

   ```shell
   DI_EFFECT_CUTOVER_STAGE_STABILITY_OUTPUT_JSON=var/artifacts/work_tracking/stability_window/switch_control_plane/cutover_stage.json
   ```

---

## P3 Deep Doc-Governance Playbook

### Hard Terminology Rules

1. Tool capability and repository directory convention must be written separately.
1. The official OpenSpec directory model and the repository-local
   `openspec/{specs,changes,decisions}` surfaces must be explicitly mapped and never blurred
   together.
1. The CLI path and the MCP / IDE bridge path must be documented side by side, with the CLI as the
   primary route.

### Batched Execution

Each batch follows the same order:

1. Update authority documents first (blueprint + SSOT reference).
1. Update planning documents second (`planning/active`).
1. Run DocOS and the documentation gates last, and archive the evidence.

Minimum gates for this batch:

1. `di-effect docs check fast`
1. `di-effect policy run --mode fast --working-tree-scope`

---

## Actual OpenSpec Invocation Surface

### OpenSpec (Official Capability)

The primary route is the CLI. This repository adds only thin adaptation and does not rewrite the
semantic engine.

```powershell
di-effect repo openspec official --help
di-effect repo openspec official init
di-effect repo openspec official validate
```

If the machine does not provide a global command, use a transient invocation:

```powershell
npx --yes @fission-ai/openspec --help
```

### Repository-Native Drift Gate

The repository emits drift and specification evidence through standard checks and does not depend on
an external drift adapter.

```powershell
di-effect repo openspec check spec-deltas --help
```

---

## Relationship to the IDE Interaction Plane

1. PyCharm + AI Assistant, VS Code, and CLI-only are the validated interaction layers. No
   platform-specific acceptance branch remains active.
1. Actions triggered from the interaction layer must return to the same CLI / MCP contract. Each IDE
   must not invent its own semantics.
1. Primary-provider switching (`control_plane` / GitLab projection) must be policy-driven, never
   IDE-driven.

---

## Exit Conditions

The P2/P3 batch is complete only when all of the following hold:

1. The stability-window threshold is satisfied, including `required_runs` and zero drift.
1. Documentation gates are green (`DocOS + policy fast`).
1. Authority documents no longer mix tool capability, directory convention, and control-plane
   semantics into a single term.

---

## P4 Primary-Master Switch Drill (Forward + Reverse Once)

Archived orchestrator:

- Controller-switch drill bundle, superseded by current work-tracking sync leaf commands.

Default chain:

1. forward: `primary -> secondary`
1. rollback: `secondary -> primary`
1. Each chain runs `provider_status + reconcile + projection`.

Key switches:

1. `--allow-drift/--exit-on-drift`
1. `--continue-on-failure/--fail-fast`
1. `--mirror-apply/--mirror-dry-run`
1. Optional pre/post cutover planning was part of the archived bundle; current execution keeps
   reconciliation and projection as concrete leaf commands.

Recommended command:

```powershell
di-effect repo workflow reconcile `
  --source-provider control_plane `
  --target-provider gitlab `
  --env-file .config/env/tools/.env.tools.local `
  --allow-drift `
  --output-json var/artifacts/work_tracking/daily/switch_control_plane.reconcile.json
di-effect repo workflow projection `
  --source-provider control_plane `
  --target-provider gitlab `
  --env-file .config/env/tools/.env.tools.local `
  --dry-run `
  --output-json var/artifacts/work_tracking/daily/switch_control_plane.projection.json
```

Outputs:

1. summary: `var/artifacts/work_tracking/master_switch_drill/switch_control_plane.json`
1. step reports: `var/artifacts/work_tracking/master_switch_drill/*.json`

Optional policy-gate integration:

1. `DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH=true`
1. `DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_PRIMARY_PROVIDER=control_plane`
1. `DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_SECONDARY_PROVIDER=gitlab`
1. `DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_REQUIRE_READY=true`
1. `DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_ALLOW_DRIFT=true`
1. `DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_CONTINUE_ON_FAILURE=true`
1. `DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_RUN_CUTOVER_DRY_RUN=false`
1. Environment:

   ```shell
   DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_ENV_FILE=.config/env/tools/.env.tools.local
   ```

1. `DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_NO_ENV_FILE=false`
1. `DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_USE_MCP_AUTH_FALLBACK=true`
1. Environment:

   ```shell
   DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_OUTPUT_JSON=var/artifacts/work_tracking/master_switch_drill/switch_control_plane/policy.json
   ```
