---
Status: stable
Date: 2026-04-14
---

# Execution Wave Status and Next Batch (A+B+C+D+E+F+G)

- **Status**: Active
- **Last Updated**: 2026-04-10

## 当前执行结论

本轮已从“阶段口号”推进到“可验证门禁落地”。

已完成闭环：

1. A（active 池疏通）：已完成。
1. B（legacy 残留收口）：已完成。
1. C（control-plane 任务板陈旧项清理）：已完成首轮关键收敛。
1. D（DocOS 深治理与结构拆分）：已完成。
1. F（handoff 机制产品化）：已完成并接入 policy gate。

已全部完成：

1. E（ready 队列收敛与机会池执行策略）：已完成。
1. G（最终验收与冻结）：已完成。

回归 `Tao + Subject + Transition + Chronicle` 主线前，又补完成一轮前置清障：

1. H（command kernel convergence and residue erasure pre-work）：已完成。

______________________________________________________________________

## 已完成批次（含证据）

### A：active pool decongestion（完成）

1. 113 个已接受项已批量规范归档到 canonical `openspec/changes/archive/<date-slug>/` 目录。
1. 同批修复文档门禁噪声（外链稳定化、规划文档结构/格式修复）。
1. 提交并推送：`3c288d87`。

### B：legacy residue closure（完成）

1. 活跃范围 legacy 术语门禁通过：`python -m scripts.checks.check_active_legacy_terms`。
1. 非语义命名门禁通过：`python -m scripts.checks.check_non_semantic_naming`。
1. 残留集中在检测器与历史证据面，不再污染 active authority surface。

### C：control-plane/taskboard cleanup（首轮完成）

1. 识别并处理陈旧任务：`skill-opp-coordination-d980810b`（旧 skill 指向 `di-effect-decp2-coordination`）。
1. 通过控制面状态迁移将其从 `ready` 队列移出并归档到 done/merged。
1. refactor 队列执行过一轮收敛（`create=3`、`close=6`，净减少 3）。

### D：DocOS deep governance（完成）

1. `repo-governance-operating-model.md` 拆分为主体+appendices 索引。

1. appendices 再拆分为语义化两卷，消除 soft-size 超限告警：

   1. `...APPENDICES_CORE_SURFACES.md`（A-G）
   1. `...APPENDICES_ASSURANCE_AND_RULES.md`（H-K）

1. SSOT registry / doc audit / docs toctree 已联动刷新并通过 gate。

1. 提交并推送：`dce18c54`、`4e130ef8`。

### F：handoff recoverability productization（完成）

1. 新增生成脚本：`python -m scripts.maintenance.generate_handoff_recovery_contract`。

1. 新增校验脚本：`python -m scripts.checks.check_handoff_recovery_contract`。

1. 产物路径固定：`var/artifacts/handoffs/recovery_contract.json`。

1. `run_policy` 已接入两道门：

   1. `Generate handoff recovery contract`
   1. `Check handoff recovery contract`

1. changed-only 引入 `handoff` 变更标志，避免非相关变更触发。

1. 相关单测已补齐并通过。

### E：ready queue convergence（完成）

1. 已闭环并推送 6 个 ready 项：

   1. `refactor-3152b7923add`：拆分 `resource_tool` health 执行子模块（提交：`e859763f`）。
   1. `skill-opp-coordination-9f3645ac`：补齐控制面 `AGENT_ID/--agent` 强约束（提交：`b892f766`）。
   1. `skill-opp-skills-platform-deee38f1`：补齐 `--work-provider control_plane` 与命令漂移防护（提交：`a8259a35`）。
   1. `skill-opp-quality-gates-be091882`：强化 changed-only 质量门禁分层（提交：`7bcf6ffe`）。
   1. `skill-opp-feature-delivery-cbe49560`：强化 feature delivery 的 changed-scope 优先执行顺序（提交：`312dceea`）。
   1. `skill-opp-docs-governance-a9914424`：补齐 `update_doc_auto_blocks` 漂移修复路径（提交：`3f4b5db6`）。

1. 控制面投影已收敛到：`ready=0`、`merged=47`。

### H：command kernel convergence and residue erasure pre-work（完成）

1. active source 命令入口已统一收敛到 `prepare_cli_args(...)`，底层配置注入统一下沉为
   `apply_config(...)`。
1. `scripts/maintenance/**`、`packages/di-effect-tooling/**`、`packages/di-effect-cli/**` 与若干
   小表面积脚本入口已完成 sweep，不再依赖退役 wrapper。
1. `.config/tooling/repo/cli_config.toml` 已收敛为仅允许 `prepare_cli_args` 作为 governed
   entrypoint token。
1. active repo 已清除退役词法残余；残余回归由
   `tests/unit/scripts/test_*command_kernel_residual.py` 与
   `tests/unit/di_effect_tooling/test_command_kernel_residual.py` 兜底。
1. 验证已通过：多批 `ruff check`、多批 `pytest --no-cov`，以及
   `git -c core.fsmonitor=false diff --check`。

______________________________________________________________________

## 当前硬门禁状态

本轮已通过：

1. `python -m pytest tests/unit/scripts/test_generate_handoff_recovery_contract.py --no-cov`
1. `python -m pytest tests/unit/scripts/test_check_handoff_recovery_contract.py --no-cov`
1. `python -m pytest tests/unit/scripts/test_run_policy.py --no-cov`
1. `python -m scripts.run.run_doc_checks_fast`
1. `python -m scripts.run.run_policy --mode fast --changed-only`
1. `python -m scripts.checks.check_active_legacy_terms`
1. `python -m scripts.checks.check_non_semantic_naming`
1. `python -m scripts.run.run_policy --mode full`

说明：本次变更新增 CLI 脚本后，已同步 `CLI inventory` 与 `completion scripts`，避免后续 gate 漂移。

______________________________________________________________________

## E/G 收官结果

### E：ready 队列收敛（完成）

1. 最新控制面投影：`ready=0`、`merged=47`。
1. `skills-evolution` 与 `refactor-evolution` 的 ready 存量均已清空，任务板处于收口完成态。

### G：最终验收与冻结（完成）

1. 全量 gate 跑绿（含 `run_policy --mode full`）。
1. active 残留扫描全绿（legacy、非语义命名）。
1. 质量工具清单产物已刷新：[`docs/_generated/quality_tooling_inventory.md`](../../_generated/quality_tooling_inventory.md)。

______________________________________________________________________

## 风险与约束

1. GitLab provider apply 仍可能因环境/凭据波动失败；control-plane 本地状态路径可持续运行。
1. IDE 交互面收敛到 PyCharm + VS Code + CLI 三轨，禁止再引入平台专属验收分支阻塞主链路。
1. 节奏型目标（周/月）已永久终止，不作为执行输入。

______________________________________________________________________

## 触发式验收增量证据（2026-03-21）

1. `code_change`

   - `python -m scripts.run.run_problem_triggered_acceptance --trigger code_change --run-id runmode_20260321_code_change`
   - 结果：`status=pass`，`failed_count=0`

1. `control_plane_risk`

   - `python -m scripts.run.run_problem_triggered_acceptance --trigger control_plane_risk --run-id runmode_20260321_control_plane_risk`
   - 结果：`status=pass`，`failed_count=0`

1. `high_risk_or_regression`

   - `python -m scripts.run.run_problem_triggered_acceptance --trigger high_risk_or_regression --run-id runmode_20260321_high_risk`
   - 结果：`status=pass`，`failed_count=0`

统一证据路径：

1. `var/artifacts/autonomy/problem_triggered_acceptance/latest.json`
1. `var/artifacts/autonomy/problem_triggered_acceptance/index.jsonl`

______________________________________________________________________

## 门禁回归与修复记录（2026-03-24）

2026-03-21 至 2026-03-24 期间，大规模文档治理重构（DocOS 重组、ADR 重命名、registry 再生成等）
产出 664 个未提交文件，导致以下门禁回归：

1. `run_policy` 失败：`generate_docos_artifacts.py` 直接 import typer 违反 CLI 框架规范 + CLI inventory 过期。
1. `run_doc_checks_fast` 失败：19 个包 CHANGELOG 文件 EOF 格式问题。
1. autonomy governor 因 `changed_files=341 > budget=60` 拒绝通过。

修复措施（2026-03-24 完成）：

1. 修复 `assembly_dependency_contracts.toml` 中 plan candidates 路径适配文件重命名。
1. 修复 `run_autonomy_foundation_rollout.py` 重复 import。
1. 修复 5 个 docs 文件的 HR 样式（`______` → `---`）。
1. 分 5 批提交所有堆积变更，working tree 从 664 文件降至 0。
1. `run_policy --mode fast --changed-only` 恢复全绿。

教训：大规模重构必须分批提交，不得堆积超过 autonomy budget（60 文件）。
