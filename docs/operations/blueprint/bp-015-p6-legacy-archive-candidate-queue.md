# P6 Archive Candidate Queue and Execution Checklist

- **Status**: Frozen
- **Last Updated**: 2026-03-19

## 目标

把 `planning/02` 的 `Archive Candidate` 从“文字标注”推进到“可执行队列”，保证后续归档动作可审计、可回滚、可批量运行。

______________________________________________________________________

## 队列范围（当前批次）

| 文档                                                   | 当前角色                | 队列状态             | 触发归档前置条件                                   |
| ------------------------------------------------------ | ----------------------- | -------------------- | -------------------------------------------------- |
| `04-enterprise-agentic-full-picture-blueprint.md`      | 已从 `planning/02` 清理 | Archived (Finalized) | 蓝图 `02/03/05` 已覆盖全部操作入口且有证据链接     |
| `10-authority-lock-gitlab-single-master-plan.md`       | 已从 `planning/02` 清理 | Archived (Finalized) | 蓝图 `02/03/12` 覆盖 authority-lock 日常操作与回滚 |
| `13-information-architecture-canonicalization-plan.md` | 已从 `planning/02` 清理 | Archived (Finalized) | 蓝图 `01/02/08` 覆盖 DocOS 与结构治理主入口        |
| `07-enterprise-agentic-master-execution-plan.md`       | 已从 `planning/02` 清理 | Archived (Finalized) | 蓝图 `02/03/07` 覆盖执行总览与批次推进入口         |

______________________________________________________________________

## Wave-1 apply 执行结果（2026-03-19）

1. `04/10/13` 三份历史主题正文已下沉到 `docs/ssot/planning/00/archive/`。
1. 原路径在 Wave-1/2 阶段曾短暂保留 pointer，已在 Wave-3 清理完成。
1. `planning/02/README.md` 已收敛为 `Archived (Finalized)` 状态并补充 archive 路径入口。

______________________________________________________________________

## Wave-2 apply 执行结果（2026-03-19）

1. `07` 历史总览正文已下沉到 `docs/ssot/planning/00/archive/`。
1. 原路径在 Wave-2 阶段曾使用 migration-window pointer，已在 Wave-3 删除。
1. `planning/02/README.md` 与 registry 已同步 `Archived (Finalized)` 映射。

______________________________________________________________________

## Wave-3 cleanup 执行结果（2026-03-19）

1. 迁移窗口 pointer 已直接移除，不再保留观察期。
1. `planning/02` 活跃入口与关联文档已全部改链到 `00/02_ARCHIVE` 或蓝图权威文档。
1. 队列状态已收敛为 `Archived (Finalized)`。

______________________________________________________________________

## 执行批次模板

每一批归档动作都按同一模板执行：

1. `precheck`：确认 Authority 指针、Archive Candidate 条件与 README 映射一致。
1. `dry-run`：执行文档门禁，验证无引用断裂。
1. `apply`：执行 `git mv` 下沉归档并更新索引指针。
1. `validate`：重跑 `run_doc_checks_fast` + `run_policy --mode fast --changed-only`。
1. `release`：提交并推送，记录 evidence 和 rollback 指针。

______________________________________________________________________

## 推荐命令骨架

```powershell
# precheck

- **Status**: Active
- **Last Updated**: 2026-03-24
python -m scripts.run.run_planning_archive_candidate_queue_dry_run --no-run-gates
python -m scripts.run.run_doc_checks_fast
python -m scripts.run.run_policy --mode fast --changed-only

# apply（按当前队列逐项执行）

- **Status**: Active
- **Last Updated**: 2026-03-24
# - 将候选文档正文下沉到 docs/ssot/planning/00/archive/

- **Status**: Active
- **Last Updated**: 2026-03-24
# - 更新 docs/ssot/planning/02/README.md 权威映射

- **Status**: Active
- **Last Updated**: 2026-03-24
# - 默认直接 finalize；仅在高风险主题且有明确豁免时短暂保留 pointer

- **Status**: Active
- **Last Updated**: 2026-03-24

# format changed docs

- **Status**: Active
- **Last Updated**: 2026-03-24
python -m scripts.run.run_markdown_format docs/ssot/planning docs/local-first-decoupling-blueprint

# validate

- **Status**: Active
- **Last Updated**: 2026-03-24
python -m scripts.run.run_planning_archive_candidate_queue_dry_run
python -m scripts.run.run_doc_checks_fast
python -m scripts.run.run_policy --mode fast --changed-only
```

______________________________________________________________________

## Evidence 与回滚

每批必须记录：

1. 批次时间、执行人、提交 SHA。
1. 迁移文档清单（source -> target）。
1. 门禁结果与失败重试记录。
1. 回滚命令（`git revert <sha>` 或按文件反向 `git mv`）。

回滚原则：

1. 先恢复索引与入口，再恢复历史文档。
1. 只回滚当前批次，不回滚已验证通过的其他批次。

______________________________________________________________________

## 验收标准

1. 队列中文档都具备 `Current Authority` 与 `Archive Candidate` 元数据。
1. 每次下沉后，`planning/02/README.md` 仍保留可读映射，不出现断链。
1. 文档与策略门禁持续全绿。
