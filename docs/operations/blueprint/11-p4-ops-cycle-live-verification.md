# 11 P4 Ops-Cycle Live 验证

- **Status**: Active
- **Last Updated**: 2026-03-24

最后更新：2026-03-19

## 1. 目标

验证统一运维编排器 `run_work_tracking_ops_cycle` 在真实本地环境中可稳定联通：

1. `reconcile`（命令参数为 `--run-daily-reconcile`）
1. `stability_window`
1. `master_switch_snapshot`

并验证 `run_policy` 的可选 `ops-cycle gate` 可直接触发同一链路。

---

## 2. 直接运行（live）

执行命令（节选）：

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

结果：

1. `status=pass`
1. `step_count=3`
1. `failed_count=0`

证据：

1. `var/artifacts/work_tracking/ops_cycle/live.json`
1. `var/artifacts/work_tracking/ops_cycle/archive/ops_cycle.ops_cycle_live_20260319.json`
1. `var/artifacts/work_tracking/ops_cycle/index.ndjson`

---

## 3. Policy Gate 联动（live）

设置 `DI_EFFECT_POLICY_WORK_TRACKING_OPS_CYCLE=true` 后执行：

```powershell
python -m scripts.run.run_policy --mode fast --changed-only
```

结果：

1. `Run work-tracking ops cycle` 步骤执行成功
1. policy 总体通过（`Policy gates completed successfully`）

证据：

1. `var/artifacts/work_tracking/ops_cycle/policy.live.json`
1. `var/artifacts/work_tracking/ops_cycle/archive/policy.live/ops_cycle.20260319_032416.json`
1. `var/artifacts/work_tracking/ops_cycle/index.policy.live.ndjson`

---

## 4. 结论

`ops-cycle` 已完成“脚本入口 + 策略入口 + 证据归档”三位一体验证，可直接接入
问题触发与风险触发执行链路。
