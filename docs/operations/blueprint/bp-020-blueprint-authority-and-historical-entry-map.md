# 蓝图权威链路与历史证据入口映射

- **Status**: Active
- **Last Updated**: 2026-03-24

最后更新：2026-03-21

## 目的

解决蓝图目录“哪些文档定义当前执行、哪些文档只是历史证据”的混用问题。

本文件定义统一入口规则，防止执行再次被历史阶段文档带偏。

---

## 当前权威链路（执行依据）

以下文档属于当前可执行权威链路：

1. `bp-001-current-state-full-picture-plain-language.md`
1. `bp-002-target-end-state-perfect-design.md`
1. `bp-004-implementation-program-and-legacy-erasure.md`
1. `bp-005-ide-adapter-strategy-pycharm-vscode.md`
1. `bp-006-tool-capability-contract-openspec.md`
1. `bp-008-execution-wave-status-and-next-batch.md`
1. `bp-016-p8-final-acceptance-and-baseline-freeze.md`
1. `bp-020-blueprint-authority-and-historical-entry-map.md`
1. `bp-021-problem-triggered-execution-and-handoff-hardening-plan.md`

当前执行默认入口：

1. `python -m scripts.run.run_problem_triggered_acceptance --trigger <type>`

---

## 历史证据链路（只读参考）

以下文档保留为历史证据，不作为新任务输入：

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

## 冲突裁决规则

当文档之间出现冲突时，按以下优先级裁决：

1. `15`（终局冻结）优先于所有阶段文档。
1. `07`（当前执行状态）优先于历史证据文档。
1. `21`（触发入口与 handoff 契约）优先于旧阶段命令示例。
1. 历史证据链路只提供“当时做了什么”，不定义“现在应做什么”。

---

## 维护约束

1. 新增蓝图文档必须显式归类为“权威链路”或“历史证据链路”。
1. 不允许新增“未归类”文档进入蓝图索引。
1. 若历史证据与当前权威冲突，只更新权威文档，不反向修改历史事实记录。
1. 不得把周/月节奏型目标重新引入权威链路。
