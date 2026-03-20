# 本地优先解耦蓝图（Full Picture）

最后更新：2026-03-20

本目录给出三件事：

1. 现状全景（说人话，不绕概念）
1. 终局完美设计（本地优先、可插拔、可切主控、不重复造轮子）
1. 最佳落地路径（含短暂双轨、废弃标记窗口、最终彻底删除残留）

---

## 当前权威执行链（只看这一组即可落地）

1. `01_CURRENT_STATE_FULL_PICTURE_PLAIN_LANGUAGE.md`
1. `02_TARGET_END_STATE_PERFECT_DESIGN.md`
1. `03_IMPLEMENTATION_PROGRAM_AND_LEGACY_ERASURE.md`
1. `04_IDE_ADAPTER_STRATEGY_PYCHARM_VSCODE_JETBRAINS_AIR.md`
1. `05_TOOL_CAPABILITY_CONTRACT_OPENSPEC_SPECKIT_SPECFACT.md`
1. `07_EXECUTION_WAVE_STATUS_AND_NEXT_BATCH.md`
1. `15_P8_FINAL_ACCEPTANCE_AND_BASELINE_FREEZE.md`
1. `20_BLUEPRINT_AUTHORITY_AND_HISTORICAL_ENTRY_MAP.md`
1. `21_PROBLEM_TRIGGERED_EXECUTION_AND_HANDOFF_HARDENING_PLAN.md`

默认执行入口：

1. `python -m scripts.run.run_problem_triggered_acceptance --trigger <type>`

---

## 条件链路（当前停用）

1. `16_JETBRAINS_AIR_MAC_VALIDATION_RUNBOOK.md`（仅在具备 macOS 主机时恢复）

---

## 历史证据链路（只读，不作为新增目标输入）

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

## 适用范围

- 工作控制面（YouTrack / GitLab）
- 规范与决策面（OpenSpec / SpecKit / SpecFact）
- 运行时治理（Docker-first）
- 文档治理（DocOS）
- 自动演进与机会挖掘（opportunity/evolution）
- 多 agent 角色协同（10 席位约束）

---

## 当前执行原则

1. 停止新增“周度/月度”类节奏型目标。
1. 仅保留问题触发、风险触发、变更触发的验证与修复动作。
1. 历史演练文档只作为证据留存，不再作为新任务来源。
