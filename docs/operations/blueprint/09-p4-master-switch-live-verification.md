# 09 P4 主控回切 Live 验证记录

- **Status**: Active
- **Last Updated**: 2026-03-24

最后更新：2026-03-20

## 1. 目的

把 P4 从“脚本能力可用”推进到“真实凭据 + 真实通路 + 门禁联动可跑通”。

验证范围：

1. 直接执行 `run_work_tracking_master_switch_drill`（forward + rollback）
1. 执行 `run_work_tracking_master_switch_drill` 的 bundle 模式（含 pre/post cutover dry-run）
1. 在 `run_policy` 中启用 `master-switch` 可选 gate 并执行 fast changed-only

---

## 2. 执行命令与结果

### 2.1 直接 live 演练

```powershell
python -m scripts.run.run_work_tracking_master_switch_drill `
  --primary-provider youtrack `
  --secondary-provider gitlab `
  --env-file .config/env/tools/.env.tools.local `
  --allow-drift `
  --continue-on-failure `
  --output-json var/artifacts/work_tracking/master_switch_drill/switch_youtrack.live.json
```

结果：`status=pass`, `failed=0`, `step_count=6`

### 2.2 bundle live 演练（含 pre/post cutover）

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

结果：`status=pass`, `failed=0`, `step_count=8`

### 2.3 policy gate 联动验证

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

结果：`run_policy` 通过，且 `master-switch` gate 执行结果为 `pass`

### 2.4 W3 批次 live bundle 复验（2026-03-20）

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

结果：`status=pass`, `failed=0`, `step_count=8`

---

## 3. 产物位置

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

---

## 4. 关键观察

1. `youtrack` 与 `gitlab` 均达到 `ready=yes`，主控与适配器凭据就绪。
1. forward/rollback 双向 `dual_track_reconcile` 均为 `drift_count=0`。
1. `state_mirror` dry-run 未产生失败动作（`failed_actions=0`）。
1. policy 门禁可稳定触发 `master-switch` gate，并在 fast 模式通过。

---

## 5. 下一步

1. 纳入 `control_plane_risk` 与 `high_risk_or_regression` 触发链路，
   作为“问题触发时的一键验收”而不是周期性任务。
1. 继续收敛执行入口：优先通过 `run_problem_triggered_acceptance` 调度，
   直接运行单脚本仅保留为迁移期兼容路径。
1. 迁移窗口结束后，删除文档中已标注废弃的手工拼接命令示例。
