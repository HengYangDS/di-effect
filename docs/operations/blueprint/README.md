# 本地优先解耦蓝图（Full Picture）

- **Status**: Active
- **Last Updated**: 2026-03-24

最后更新：2026-03-21

本目录给出三件事：

1. 现状全景（说人话，不绕概念）
1. 终局完美设计（本地优先、可插拔、可切主控、不重复造轮子）
1. 最佳落地路径（含短暂双轨、废弃标记窗口、最终彻底删除残留）

---

## 当前权威执行链（只看这一组即可落地）

1. `bp-001-current-state-full-picture-plain-language.md`
1. `bp-002-target-end-state-perfect-design.md`
1. `bp-004-implementation-program-and-legacy-erasure.md`
1. `bp-005-ide-adapter-strategy-pycharm-vscode.md`
1. `bp-006-tool-capability-contract-openspec.md`
1. `bp-008-execution-wave-status-and-next-batch.md`
1. `bp-016-p8-final-acceptance-and-baseline-freeze.md`
1. `bp-020-blueprint-authority-and-historical-entry-map.md`
1. `bp-021-problem-triggered-execution-and-handoff-hardening-plan.md`

默认执行入口：

1. `python -m scripts.run.run_problem_triggered_acceptance --trigger <type>`

---

## 历史证据链路（只读，不作为新增目标输入）

1. `bp-007-w0-baseline-freeze-conflict-matrix.md`
1. `bp-009-p2-p3-stability-window-and-doc-governance-playbook.md`
1. `bp-010-p4-master-switch-live-verification.md`
1. `bp-011-p4-master-switch-snapshot-runbook.md`
1. `bp-012-p4-ops-cycle-live-verification.md`
1. `bp-013-p5-p6-active-scope-guard-and-provider-contract-decoupling.md`
1. `bp-014-p6-legacy-theme-pruning-roadmap.md`
1. `bp-015-p6-legacy-archive-candidate-queue.md`
1. `bp-017-run-mode-operations-and-slo.md`
1. `bp-018-weekly-run-mode-report-template.md`
1. `bp-019-monthly-full-chain-rehearsal-2026-03.md`

---

## 适用范围

- 工作控制面（YouTrack / GitLab）
- 规范与决策面（OpenSpec）
- 运行时治理（Docker-first）
- 文档治理（DocOS）
- 自动演进与机会挖掘（opportunity/evolution）
- 多 agent 角色协同（10 席位约束）

---

## 当前执行原则

1. 停止新增“周度/月度”类节奏型目标。
1. 仅保留问题触发、风险触发、变更触发的验证与修复动作。
1. 历史演练文档只作为证据留存，不再作为新任务来源。
