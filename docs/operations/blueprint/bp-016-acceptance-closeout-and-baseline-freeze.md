# Acceptance Closeout and Baseline Freeze

- **Status**: Active
- **Last Updated**: 2026-03-27

最后更新：2026-03-27

## 结论

本地优先解耦蓝图 `P0 -> P8` 已完成终局验收。

终局判定结果：

1. 通过：零残留门禁（活跃范围）全绿。
1. 通过：主控可切换（YouTrack \<-> GitLab）且演练通过。
1. 通过：可恢复性达标（checkpoint/handoff 新会话恢复锚点已生成）。
1. 通过：关键门禁（DocOS/doc checks/policy fast）全绿。
1. 通过：兼容 profile `gitlab-first` 已从活跃配置、检查脚本、单测退役。
1. 通过：IDE 交互面统一到 PyCharm + VS Code + CLI，移除平台专属验收分支。

______________________________________________________________________

## 验收范围与标准映射

本次终局验收按
[`bp-004-implementation-program-and-legacy-erasure.md`](./bp-004-implementation-program-and-legacy-erasure.md)
中 `3.10 P8` 与 `9. 终局判定（硬性）` 执行。

| 验收项     | 标准                                 | 结果 |
| ---------- | ------------------------------------ | ---- |
| 零残留     | 活跃面 legacy 残留清零并持续门禁     | 通过 |
| 可切换     | 主控切换演练成功，无漂移阻塞         | 通过 |
| 可恢复     | 新会话可依据 checkpoint/handoff 恢复 | 通过 |
| 关键 gates | 文档治理 + 策略门禁 + 执行链路       | 通过 |
| 兼容收口   | 移除 legacy profile 与硬编码旧入口   | 通过 |

______________________________________________________________________

## 关键证据

### 工作控制面与切换能力

1. `var/artifacts/work_tracking/master_switch_drill/final.live.json`
   当前 `status=pass`、`failed_count=0`。
1. `var/artifacts/work_tracking/ops_cycle/w4_batch2.live.json`
   当前 `summary.status=pass`、`summary.failed_count=0`。
1. `var/artifacts/work_tracking/stability_window/w4_batch2.live.json`
   当前 `summary.status=pass`、`summary.evaluated_runs=5`、`summary.peak_drift=0`。
1. `var/artifacts/autonomy/cutover_stage_rollout_report.w4_batch2.rerun.json`
   当前 `ok=true`、`failed_stages=0`（8 stages）。

### 可恢复性（新会话恢复锚点）

1. `var/evidence/rollout/checkpoints/20260320T052422Z-p8-final-acceptance.json`
1. `var/evidence/rollout/handoffs/20260320T052422Z-p8-final-acceptance.md`

### 零残留门禁

下列检查均已通过：

1. `python -m scripts.checks.check_no_shims_or_deprecated`
1. `python -m scripts.checks.check_legacy_selector_residue`
1. `python -m scripts.checks.check_opaque_stage_markers`
1. `python -m scripts.checks.check_no_backup_artifacts`
1. `python -m scripts.checks.check_active_legacy_terms`
1. `python -m scripts.checks.check_non_semantic_naming`

### 文档治理（DocOS）

1. `python -m scripts.run.run_docos_rollout --mode apply --from batch-00 --to batch-06 --continue-on-error`
1. `python -m scripts.run.run_docos_rollout --mode check --from batch-00 --to batch-06 --continue-on-error`
1. [`docs/_meta/registry.toml`](../../_meta/registry.toml) 已同步到 `updated = "2026-03-20"`。

______________________________________________________________________

## 兼容收口结果

已完成 `gitlab-first` 兼容 profile 退役：

1. 从 [`.config/tooling/mcp/assembly.toml`](../../../.config/tooling/mcp/assembly.toml) 移除 `contract_profiles`、`profiles` 与 `gate.provider.foundation` 对应条目。
1. 从 [`scripts/checks/check_policy_ssot_guard.py`](../../../scripts/checks/check_policy_ssot_guard.py) 移除硬编码 profile 字面量。
1. 从 [`scripts/checks/check_work_tracking_provider_contract.py`](../../../scripts/checks/check_work_tracking_provider_contract.py) 移除 optional compatibility 约束。
1. 相关单测已替换到 `agentic-team-gitlab` 主路径并通过回归。

______________________________________________________________________

## 基线冻结

冻结范围：

1. 主控路径：`youtrack`（single-master）+ `gitlab`（adapter/mirror）。
1. GitLab 主路径 profile：`agentic-team-gitlab`。
1. 文档治理主路径：DocOS `batch-00 -> batch-06`。
1. 门禁主路径：`run_doc_checks_fast` + `run_policy --mode fast --changed-only` + 活跃范围 legacy/命名门禁。

冻结后策略：

1. 不再恢复 `gitlab-first` 兼容 profile（除非显式回滚决策）。
1. 新增/变更脚本不得引入非语义命名与 legacy 术语回流。
1. 验证入口改为“触发式”：问题触发、风险触发、重大变更触发时执行
   `ops_cycle + stability_window + cutover_stage_rollout` 组合验收。

______________________________________________________________________

## 收口说明

本蓝图实施阶段视为完成，后续进入问题导向维护阶段：

1. 触发式验证：仅在异常、风险或重大变更出现时执行链路验收脚本。
1. 变更收敛：所有新增设计变更走常规 `openspec/changes/<slug>/` 流程，不再以迁移波次口径管理。
1. 节奏文档冻结：`17/18/19` 保留为历史证据，不再扩展为新的目标体系。
1. IDE 策略：不再维护平台专属例外状态，统一走同一主链路验收门禁。

______________________________________________________________________

## 验收后回归记录（2026-03-24）

P8 验收于 2026-03-20 通过，但 2026-03-21 至 2026-03-24 期间的大规模文档治理重构
（DocOS 重组、ADR 重命名、registry 再生成）引入门禁回归：

1. 664 个文件未提交，超出 autonomy budget。
1. `run_policy` 因新增脚本违反 CLI 框架规范而失败。
1. `run_doc_checks_fast` 因 CHANGELOG EOF 格式问题而失败。

已于 2026-03-24 修复并恢复全绿（详见 bp-008 门禁回归与修复记录）。

结论：P8 验收结论本身有效，回归由后续变更引入而非验收遗漏。
后续大规模重构须遵守分批提交纪律以防止类似回归。
