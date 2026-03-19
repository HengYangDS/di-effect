# 14 P6 planning/02 归档候选队列与执行清单

最后更新：2026-03-19

## 1. 目标

把 `planning/02` 的 `Archive Candidate` 从“文字标注”推进到“可执行队列”，保证后续归档动作可审计、可回滚、可批量运行。

---

## 2. 队列范围（当前批次）

| 文档                                                   | 当前角色                | 队列状态             | 触发归档前置条件                                   |
| ------------------------------------------------------ | ----------------------- | -------------------- | -------------------------------------------------- |
| `04_ENTERPRISE_AGENTIC_FULL_PICTURE_BLUEPRINT.md`      | 已从 `planning/02` 清理 | Archived (Finalized) | 蓝图 `02/03/05` 已覆盖全部操作入口且有证据链接     |
| `10_AUTHORITY_LOCK_GITLAB_SINGLE_MASTER_PLAN.md`       | 已从 `planning/02` 清理 | Archived (Finalized) | 蓝图 `02/03/12` 覆盖 authority-lock 日常操作与回滚 |
| `13_INFORMATION_ARCHITECTURE_CANONICALIZATION_PLAN.md` | 已从 `planning/02` 清理 | Archived (Finalized) | 蓝图 `01/02/08` 覆盖 DocOS 与结构治理主入口        |
| `07_ENTERPRISE_AGENTIC_MASTER_EXECUTION_PLAN.md`       | 已从 `planning/02` 清理 | Archived (Finalized) | 蓝图 `02/03/07` 覆盖执行总览与批次推进入口         |

---

## 2.1 Wave-1 apply 执行结果（2026-03-19）

1. `04/10/13` 三份历史主题正文已下沉到 `docs/ssot/planning/00/02_ARCHIVE/`。
1. 原路径保留精简 pointer 文档，保证迁移窗口内历史链接不失效。
1. `planning/02/README.md` 已标注 `Applied (Pointer)` 并补充 archive 路径入口。

---

## 2.2 Wave-2 apply 执行结果（2026-03-19）

1. `07` 历史总览正文已下沉到 `docs/ssot/planning/00/02_ARCHIVE/`。
1. 原路径已替换为 migration-window pointer，保留历史链接和回滚入口。
1. `planning/02/README.md` 与 registry 已同步 `Applied (Pointer)` 映射。

---

## 2.3 Wave-3 cleanup 执行结果（2026-03-19）

1. 迁移窗口 pointer 已直接移除，不再保留观察期。
1. `planning/02` 活跃入口与关联文档已全部改链到 `00/02_ARCHIVE` 或蓝图权威文档。
1. 队列状态已收敛为 `Archived (Finalized)`。

---

## 3. 执行批次模板

每一批归档动作都按同一模板执行：

1. `precheck`：确认 Authority 指针、Archive Candidate 条件与 README 映射一致。
1. `dry-run`：执行文档门禁，验证无引用断裂。
1. `apply`：执行 `git mv` 下沉归档并更新索引指针。
1. `validate`：重跑 `run_doc_checks_fast` + `run_policy --mode fast --changed-only`。
1. `release`：提交并推送，记录 evidence 和 rollback 指针。

---

## 4. 推荐命令骨架

```powershell
# 1) precheck
python -m scripts.run.run_planning_archive_candidate_queue_dry_run --no-run-gates
python -m scripts.run.run_doc_checks_fast
python -m scripts.run.run_policy --mode fast --changed-only

# 2) cleanup 示例（跳过观察期）
git rm docs/ssot/planning/02/04_ENTERPRISE_AGENTIC_FULL_PICTURE_BLUEPRINT.md
git rm docs/ssot/planning/02/07_ENTERPRISE_AGENTIC_MASTER_EXECUTION_PLAN.md
git rm docs/ssot/planning/02/10_AUTHORITY_LOCK_GITLAB_SINGLE_MASTER_PLAN.md
git rm docs/ssot/planning/02/13_INFORMATION_ARCHITECTURE_CANONICALIZATION_PLAN.md

# 2.1) format changed docs
python -m scripts.run.run_markdown_format docs/ssot/planning/02 docs/ssot/planning/README.md

# 3) validate
python -m scripts.run.run_planning_archive_candidate_queue_dry_run
python -m scripts.run.run_doc_checks_fast
python -m scripts.run.run_policy --mode fast --changed-only
```

---

## 5. Evidence 与回滚

每批必须记录：

1. 批次时间、执行人、提交 SHA。
1. 迁移文档清单（source -> target）。
1. 门禁结果与失败重试记录。
1. 回滚命令（`git revert <sha>` 或按文件反向 `git mv`）。

回滚原则：

1. 先恢复索引与入口，再恢复历史文档。
1. 只回滚当前批次，不回滚已验证通过的其他批次。

---

## 6. 验收标准

1. 队列中文档都具备 `Current Authority` 与 `Archive Candidate` 元数据。
1. 每次下沉后，`planning/02/README.md` 仍保留可读映射，不出现断链。
1. 文档与策略门禁持续全绿。
