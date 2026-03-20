# 17 运行维护模式与 SLO

最后更新：2026-03-20

## 1. 目的

蓝图迁移阶段（P0-P8）已完成，当前进入 `Run Mode`。

本文件定义：

1. 日常/周度/月度运行节奏。
1. 关键 SLO 与告警阈值。
1. 失败时的止损与回滚动作。

---

## 2. 运行节奏

### 2.1 每日

执行入口：

```powershell
python -m scripts.run.run_daily_snapshots `
  --include-work-tracking-ops-cycle `
  --work-tracking-run-master-switch-snapshot `
  --skip-golden-path `
  --continue-on-failure
```

目标：

1. policy/doc gates 通过。
1. work-tracking ops-cycle `status=pass`。

### 2.2 每周

执行入口：

```powershell
python -m scripts.run.run_work_tracking_stability_window `
  --run-daily-reconcile `
  --required-runs 5 `
  --max-allowed-drift 0 `
  --require-ok-status
```

目标：

1. `status=pass`
1. `evaluated_runs>=5`
1. `peak_drift=0`

### 2.3 每月

执行入口：

1. `run_daily_snapshots`（含 ops-cycle + master-switch snapshot）
1. `run_work_tracking_stability_window`（月度命名 run-id）
1. `run_work_tracking_master_switch_drill`（pre/post cutover bundle）
1. `run_cutover_stage_rollout --fast --keep-going --capture-checkpoints`

目标：

1. 全链路演练报告全绿。
1. 生成 checkpoint/handoff 恢复锚点。

---

## 3. SLO 与阈值

| 指标                       | SLO    | 告警阈值 | 阻断阈值        |
| -------------------------- | ------ | -------- | --------------- |
| ops-cycle 通过率（7天）    | >= 99% | < 99%    | < 95%           |
| stability peak drift       | 0      | > 0      | > 0（立即阻断） |
| master-switch failed_count | 0      | > 0      | > 0（立即阻断） |
| cutover failed_stages      | 0      | > 0      | > 0（立即阻断） |
| doc/policy fast gate       | 100%   | 单次失败 | 连续 2 次失败   |

---

## 4. 告警分级

1. `P0`：主控锁失效、cutover stage 失败、drift 非零。
1. `P1`：ops-cycle 失败、policy/doc gate 失败。
1. `P2`：报告缺失、证据索引未更新、周报未发布。

处理时限：

1. `P0`：1 小时内止损。
1. `P1`：当日修复。
1. `P2`：72 小时内补齐。

---

## 5. 失败止损与回滚

### 5.1 单日失败（P1/P2）

1. 先重跑同一命令（保留原 run-id + 新 run-id）。
1. 若仍失败，记录阻塞并转人工处理。

### 5.2 阻断失败（P0）

1. 立即停发后续自动批次（不继续发布路径）。
1. 锁定当前主控为上一个稳定 provider 配置。
1. 使用最近一次 checkpoint/handoff 恢复上下文。
1. 修复后必须重跑：`stability_window + master_switch_drill + cutover_stage_rollout`。

---

## 6. 证据归档约定

1. 所有月度演练必须有唯一 run-id（示例：`monthly_YYYYMMDD`）。
1. 报告路径必须写入蓝图状态文档。
1. checkpoint/handoff 产物必须落在：
   - `var/evidence/rollout/checkpoints/`
   - `var/evidence/rollout/handoffs/`

---

## 7. 禁止事项

1. 不得用“人工口头通过”替代报告证据。
1. 不得把 `deferred_by_platform` 标记成“已实机通过”。
1. 不得绕过 `ControlPlanePort`、DocOS 或策略门禁直接宣告完成。
