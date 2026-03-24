# 10 P4 主控回切巡检归档 Runbook

- **Status**: Active
- **Last Updated**: 2026-03-24

最后更新：2026-03-19

## 1. 目的

把 `master-switch drill` 从一次性演练升级为可触发运行、可追溯的巡检链路。

新增脚本：

- `python -m scripts.run.run_work_tracking_master_switch_snapshot`

该脚本执行一次 `run_work_tracking_master_switch_drill`，并自动写三类产物：

1. 归档报告（按 `run_id` 命名）
1. latest 稳定路径
1. append-only NDJSON 历史索引

---

## 2. 标准命令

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

---

## 3. 产物路径

默认路径：

1. archive：`var/artifacts/work_tracking/master_switch_drill/archive/master_switch_drill.<run_id>.json`
1. latest：`var/artifacts/work_tracking/master_switch_drill/latest.json`
1. index：`var/artifacts/work_tracking/master_switch_drill/index.ndjson`
1. 每次执行的子步骤产物目录：`var/artifacts/work_tracking/master_switch_drill/runs/<run_id>/`

---

## 4. 判定规则

读取 index 最近一条：

1. `status=pass` 且 `failed_count=0`：通过
1. `status=pass_with_drift`：可继续观察，但不得进入严格切换窗口
1. `status=blocked` 或 `failed_count>0`：阻断，进入回归修复

---

## 5. 与现有流程关系

1. 该脚本是 `run_work_tracking_master_switch_drill` 的归档封装，不替代其能力。
1. 可作为触发式作业入口，也可作为 release/cutover 前预检入口。
1. 可与稳定窗口策略联动：先看 snapshot 阈值达成，再看 reconcile/stability gate。
