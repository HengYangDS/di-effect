# 17 触发式运维与 SLO（非节奏目标）

- **Status**: Active
- **Last Updated**: 2026-03-24

最后更新：2026-03-20

## 1. 目的

蓝图迁移阶段（P0-P8）已完成。

本文件定义的是“问题导向”的运行约束，而不是新的周期目标：

1. 哪些事件会触发验收链路。
1. 触发后必须执行哪些命令。
1. 失败时如何止损和回滚。

---

## 2. 触发条件（唯一入口）

出现以下任一情况才执行运维验收：

1. 主控相关变更：YouTrack/GitLab provider、任务适配层、主控锁逻辑有改动。
1. 运行时相关变更：runtime provider、workflow builder、MCP profile 选择逻辑有改动。
1. 文档治理相关变更：DocOS 批次、权威索引、legacy 清理规则有改动。
1. 线上异常：drift 非零、主控切换失败、关键 gate 失败。

不触发则不执行，不新增周报/月报型目标。

---

## 3. 触发后执行矩阵

### 3.1 代码或脚本变更触发

```powershell
python -m scripts.run.run_doc_checks_fast
python -m scripts.run.run_policy --mode fast --changed-only
```

### 3.2 主控与对账风险触发

```powershell
python -m scripts.run.run_work_tracking_cutover_dry_run --stage plan --mirror-dry-run
python -m scripts.run.run_work_tracking_master_switch_drill --mirror-dry-run --run-cutover-dry-run --cutover-stage release
python -m scripts.run.run_work_tracking_dual_track_reconcile --allow-drift
```

### 3.3 终局级风险触发（高风险或异常复发）

```powershell
python -m scripts.run.run_work_tracking_ops_cycle --run-master-switch-snapshot
python -m scripts.run.run_work_tracking_stability_window --run-daily-reconcile --required-runs 5 --max-allowed-drift 0 --require-ok-status
python -m scripts.maintenance.run_cutover_stage_rollout --fast --keep-going --capture-checkpoints
```

---

## 4. SLO 与阻断阈值

| 指标                       | SLO    | 告警阈值 | 阻断阈值        |
| -------------------------- | ------ | -------- | --------------- |
| ops-cycle 通过率（触发批） | >= 99% | < 99%    | < 95%           |
| stability peak drift       | 0      | > 0      | > 0（立即阻断） |
| master-switch failed_count | 0      | > 0      | > 0（立即阻断） |
| cutover failed_stages      | 0      | > 0      | > 0（立即阻断） |
| doc/policy fast gate       | 100%   | 单次失败 | 连续 2 次失败   |

---

## 5. 失败止损与回滚

### 5.1 一般失败（P1/P2）

1. 立即重跑同一命令并保留新旧 run-id。
1. 若仍失败，记录阻塞并切换人工修复。

### 5.2 阻断失败（P0）

1. 立即暂停后续发布路径。
1. 主控配置回退到最近稳定 provider。
1. 使用最近 checkpoint/handoff 恢复上下文。
1. 修复后必须重跑：
   `stability_window + master_switch_drill + cutover_stage_rollout`。

---

## 6. 证据与留痕

1. 每次触发执行都必须输出 JSON 报告并写入 `archive/latest/index`。
1. checkpoint/handoff 必须落在：
   - `var/evidence/rollout/checkpoints/`
   - `var/evidence/rollout/handoffs/`
1. 历史节奏文档只留档，不再作为任务规划输入。

---

## 7. 禁止事项

1. 禁止把“按周/按月执行”写成新的目标要求。
1. 禁止用口头结论替代证据文件。
1. 禁止把“平台差异导致的跳过执行”标记为“已通过实机验收”。
1. 禁止绕过 `ControlPlanePort`、DocOS 或策略门禁直接宣告完成。
