# 20 蓝图权威链路与历史证据入口映射

最后更新：2026-03-20

## 1. 目的

解决蓝图目录“哪些文档定义当前执行、哪些文档只是历史证据”的混用问题。

本文件定义统一入口规则，防止执行再次被历史阶段文档带偏。

---

## 2. 当前权威链路（执行依据）

以下文档属于当前可执行权威链路：

1. `01_CURRENT_STATE_FULL_PICTURE_PLAIN_LANGUAGE.md`
1. `02_TARGET_END_STATE_PERFECT_DESIGN.md`
1. `03_IMPLEMENTATION_PROGRAM_AND_LEGACY_ERASURE.md`
1. `04_IDE_ADAPTER_STRATEGY_PYCHARM_VSCODE_JETBRAINS_AIR.md`
1. `05_TOOL_CAPABILITY_CONTRACT_OPENSPEC_SPECKIT_SPECFACT.md`
1. `07_EXECUTION_WAVE_STATUS_AND_NEXT_BATCH.md`
1. `15_P8_FINAL_ACCEPTANCE_AND_BASELINE_FREEZE.md`
1. `20_BLUEPRINT_AUTHORITY_AND_HISTORICAL_ENTRY_MAP.md`
1. `21_PROBLEM_TRIGGERED_EXECUTION_AND_HANDOFF_HARDENING_PLAN.md`

当前执行默认入口：

1. `python -m scripts.run.run_problem_triggered_acceptance --trigger <type>`

---

## 2.1 条件链路（当前停用）

1. `16_JETBRAINS_AIR_MAC_VALIDATION_RUNBOOK.md`（仅在具备 macOS 主机时恢复）

---

## 3. 历史证据链路（只读参考）

以下文档保留为历史证据，不作为新任务输入：

1. `06_W0_BASELINE_FREEZE_CONFLICT_MATRIX.md`
1. `08_P2_P3_STABILITY_WINDOW_AND_DOC_GOVERNANCE_PLAYBOOK.md`
1. `09_P4_MASTER_SWITCH_LIVE_VERIFICATION.md`
1. `10_P4_MASTER_SWITCH_SNAPSHOT_RUNBOOK.md`
1. `11_P4_OPS_CYCLE_LIVE_VERIFICATION.md`
1. `12_P5_P6_ACTIVE_SCOPE_GUARD_AND_PROVIDER_CONTRACT_DECOUPLING.md`
1. `13_P6_LEGACY_THEME_PRUNING_ROADMAP.md`
1. `14_P6_LEGACY_ARCHIVE_CANDIDATE_QUEUE.md`
1. `17_RUN_MODE_OPERATIONS_AND_SLO.md`
1. `18_WEEKLY_RUN_MODE_REPORT_TEMPLATE.md`
1. `19_MONTHLY_FULL_CHAIN_REHEARSAL_2026_03.md`

---

## 4. 冲突裁决规则

当文档之间出现冲突时，按以下优先级裁决：

1. `15`（终局冻结）优先于所有阶段文档。
1. `07`（当前执行状态）优先于历史证据文档。
1. `21`（触发入口与 handoff 契约）优先于旧阶段命令示例。
1. 历史证据链路只提供“当时做了什么”，不定义“现在应做什么”。

---

## 5. 维护约束

1. 新增蓝图文档必须显式归类为“权威链路”或“历史证据链路”。
1. 不允许新增“未归类”文档进入蓝图索引。
1. 若历史证据与当前权威冲突，只更新权威文档，不反向修改历史事实记录。
1. 不得把周/月节奏型目标重新引入权威链路。
