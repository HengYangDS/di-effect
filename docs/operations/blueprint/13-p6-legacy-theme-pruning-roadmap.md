# 13 P6 文档治理：planning/02 主题裁剪路线图

- **Status**: Active
- **Last Updated**: 2026-03-24

最后更新：2026-03-19

## 1. 目标

1. 把 `docs/planning/02` 从“混合历史与现行叙事”收敛到“可执行入口 + 历史归档边界”。
1. 保留迁移追溯价值，但避免历史术语被误读为当前控制面真相。

---

## 2. 裁剪原则

1. 一主题一权威入口：同主题仅保留一个当前操作入口，其他文档转历史说明或归档。
1. 历史语义显式标注：凡包含 legacy runtime 术语，必须有 `Canonical Override` 与历史说明。
1. 渐进式删除：先标注再下沉 archive，避免一次性删除导致知识断层。

---

## 3. 第一批分组（已完成基线标注）

1. `04-enterprise-agentic-full-picture-blueprint.md`
1. `07-enterprise-agentic-master-execution-plan.md`
1. `10-authority-lock-gitlab-single-master-plan.md`
1. `13-information-architecture-canonicalization-plan.md`

这四份文档已统一补齐：

1. `Canonical Override` 段落。
1. “legacy runtime 术语仅历史残留”的显式说明。

---

## 4. 第二批动作（已执行）

1. 主题映射：
   - `07` 从历史总览正文下沉为 archive
   - `04/10/13` 收敛为 archive
   - `planning/02` 仅保留最终索引入口和归档映射
1. 结构收敛：
   - 每份文档顶部统一增加 `Current Authority` 指针，指向蓝图对应章节
   - 统一补“退出条件”：何时可从 `planning/02` 下沉到 archive
1. 归档窗口：
   - 当同主题已在蓝图目录具备完整 runbook + evidence 后，将 `planning/02` 对应文档标为 `Archive Candidate`

---

## 4.1 第二批执行快照（2026-03-19）

已完成：

1. `planning/02` 的 `04/07/10/13` 四份文档均已补齐 `Current Authority` 顶部指针。
1. 四份文档均已补齐 `Archive Candidate` 元数据与退出条件段落。
1. `docs/planning/cutover/README.md` 已新增 Wave-2 映射表并更新为四份 `Archived (Finalized)` 口径。
1. 已新增归档候选执行清单：
   `14-p6-legacy-archive-candidate-queue.md`，用于批次化执行与回滚。
1. 已完成首轮 archive apply：
   `04/10/13` 正文下沉到 `docs/planning/ecosystem/archive/`，
   `planning/02` 在该批次曾短暂保留 pointer 文档用于过渡。
1. 已完成第二轮 archive apply：
   `07` 正文下沉到 `docs/planning/ecosystem/archive/`，
   `planning/02` 在该批次同步改为 pointer 文档用于过渡。
1. 已完成第三轮 cleanup：
   `planning/02` 的 `04/07/10/13` pointer 文档已直接移除，
   活跃入口统一改为蓝图权威文档与 `00/02_ARCHIVE` 归档文档。

持续事项：

1. 蓝图 runbook/evidence 持续复核并将归档映射收敛到长期稳定状态。
1. `planning/02` 后续新增主题默认直接走“无 pointer 观察期”路径，除非有显式风险豁免。

---

## 5. 验收标准

1. `planning/02` 目录不存在未标注历史属性的 legacy runtime 术语文档。
1. `run_doc_checks_fast` 与 `run_policy --mode fast --changed-only` 全绿。
1. 每批裁剪都有变更记录与回滚路径。

---

## 6. 回滚策略

1. 文档治理仅做增量修改，按批次回滚。
1. 若出现引用断裂，优先恢复入口索引，不回滚已通过门禁的治理说明。
