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

1. `01-current-state-full-picture-plain-language.md`
1. `02-target-end-state-perfect-design.md`
1. `03-implementation-program-and-legacy-erasure.md`
1. `04-ide-adapter-strategy-pycharm-vscode.md`
1. `05-tool-capability-contract-openspec.md`
1. `07-execution-wave-status-and-next-batch.md`
1. `15-p8-final-acceptance-and-baseline-freeze.md`
1. `20-blueprint-authority-and-historical-entry-map.md`
1. `21-problem-triggered-execution-and-handoff-hardening-plan.md`

默认执行入口：

1. `python -m scripts.run.run_problem_triggered_acceptance --trigger <type>`

---

## 历史证据链路（只读，不作为新增目标输入）

1. `06-w0-baseline-freeze-conflict-matrix.md`
1. `08-p2-p3-stability-window-and-doc-governance-playbook.md`
1. `09-p4-master-switch-live-verification.md`
1. `10-p4-master-switch-snapshot-runbook.md`
1. `11-p4-ops-cycle-live-verification.md`
1. `12-p5-p6-active-scope-guard-and-provider-contract-decoupling.md`
1. `13-p6-legacy-theme-pruning-roadmap.md`
1. `14-p6-legacy-archive-candidate-queue.md`
1. `17-run-mode-operations-and-slo.md`
1. `18-weekly-run-mode-report-template.md`
1. `19-monthly-full-chain-rehearsal-2026-03.md`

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
