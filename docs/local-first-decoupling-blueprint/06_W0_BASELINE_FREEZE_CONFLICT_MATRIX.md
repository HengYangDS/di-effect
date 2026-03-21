# 06 W0 基线冻结与冲突矩阵（快速落地版）

最后更新：2026-03-17

## 1. 目的

把“当前事实、目标状态、冲突文档、处理动作”放在同一张表里，避免继续靠口头澄清。

---

## 2. 当前权威集合（W0）

以下文档在本轮迁移中具有最高解释优先级：

1. `docs/local-first-decoupling-blueprint/01_CURRENT_STATE_FULL_PICTURE_PLAIN_LANGUAGE.md`
1. `docs/local-first-decoupling-blueprint/02_TARGET_END_STATE_PERFECT_DESIGN.md`
1. `docs/local-first-decoupling-blueprint/03_IMPLEMENTATION_PROGRAM_AND_LEGACY_ERASURE.md`
1. `docs/local-first-decoupling-blueprint/04_IDE_ADAPTER_STRATEGY_PYCHARM_VSCODE.md`
1. `docs/local-first-decoupling-blueprint/05_TOOL_CAPABILITY_CONTRACT_OPENSPEC.md`
1. `docs/local-first-decoupling-blueprint/06_W0_BASELINE_FREEZE_CONFLICT_MATRIX.md`（本文）

冲突裁决规则：

1. 若 SSOT 历史文档与上述集合冲突，以上述集合为准。
1. 历史文档允许保留，但必须显式标注 `Deprecated` 或 `Historical`。

---

## 3. 冲突矩阵（首批）

| 路径                                                                     | 冲突点                                                                                                      | 动作                                                        | 状态   |
| ------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------- | ------ |
| `docs/ssot/guides/reference/15_LEGACY_CONTROL_PLANE_UNIFIED_BASELINE.md` | 把 legacy-control-plane 叙事当作当前规范主线                                                                | 改为 `Deprecated (Transitional Baseline)`，增加替代权威指针 | 已完成 |
| `docs/ssot/guides/reference/README.md`                                   | 仍把 15 号文档描述为通用统一模型                                                                            | 增加迁移说明，标注该文档为过渡基线                          | 已完成 |
| `docs/ssot/planning/README.md`                                           | 多处条目默认 legacy control-plane/legacy task orchestrator/legacy parallel spec runner 叙事且未标注历史属性 | 增加迁移说明，补充权威指向，标注历史条目                    | 已完成 |
| `docs/ssot/guides/reference/12_SPEC_WORKFLOW.md`                         | “无外部 CLI”说法与当前 OpenSpec 工具边界冲突                                                                | 改为 CLI-first，补 OpenSpec 官方目录 vs repo-local 目录边界 | 已完成 |
| `scripts/README.md`                                                      | 关键机会链路描述直接绑定历史控制面任务模型                                                                  | 改为 provider-agnostic 术语并加入迁移说明                   | 已完成 |
| `tools/README.md`                                                        | `tools/agentic` 被描述为常态主路径                                                                          | 标注为 legacy transitional 组件并声明目标移除               | 已完成 |

---

## 4. 术语映射（防止混称）

| 术语                                            | 正确含义                                        | 禁止混称                                          |
| ----------------------------------------------- | ----------------------------------------------- | ------------------------------------------------- |
| OpenSpec                                        | 官方工具能力（CLI、官方目录与流程语义）         | 不得直接等同 `openspec/{specs,changes,decisions}` |
| Spec authoring bootstrap                        | OpenSpec 官方流程（`openspec init`）           | 不得引入同赛道竞品工具冒充互补                    |
| Repo-native drift gate                          | 漂移检测/同步能力（活动链路）                  | 不得当作任务主控真相                              |
| repo-local `openspec/{specs,changes,decisions}` | 本仓治理目录契约                                | 不得称为 OpenSpec 官方目录                        |
| Control Plane                                   | 生命周期端口与 provider 适配层                  | 不得绑定某单一工具品牌                            |
| Mode-S                                          | 单 worktree 伪多 agents                         | 不得声称“真并行多 worktree”                       |
| Mode-P                                          | 多 worktrees 真多 agents                        | 不得省略主控门禁与对账                            |

---

## 5. 删除窗口（W0 冻结）

统一规则继续生效：

1. `N`：加 `DEPRECATED` 标记并给替代路径。
1. `N+1`：删除旧实现。
1. `N+2`：移除兼容尾巴与 allowlist。

W0 输出只做“标记 + 指向 + 边界冻结”，不在本批做大规模破坏性删除。

---

## 6. W1 接力输入

W1（控制面端口抽象）必须直接消费本文结果：

1. 所有新增脚本与文档使用 provider-agnostic 术语。
1. 禁止新增 legacy control-plane 直连生命周期写路径。
1. 新增检查项需要能识别“历史文档允许存在，但不得冒充当前权威”。

---

## 7. W1 快速推进状态（2026-03-17）

已完成（第一批代码解耦）：

1. 新增 `di_effect_tooling.work_tracking.tasks` 统一任务端口（已支持 `control_plane/gitlab/youtrack` task adapter）。
1. `sync_skill_evolution_tasks.py` 改为通过任务端口读写，不再直接导入
   `di_effect_cli.agents.commands.tasks`。
1. `sync_refactor_opportunity_tasks.py` 同步完成上述替换。
1. 两个脚本新增 `--work-provider` 参数并将默认值切到 `gitlab`（可显式覆盖）。
1. 增加 `tests/unit/di_effect_tooling/test_work_tracking_tasks.py` 并通过定向测试。

已完成（第二批代码解耦）：

1. `run_agentic_workflow.py` 引入 runtime provider 解析与执行器抽象：
   `work_provider` 无原生 runtime 时默认进入 `noop-fallback` 策略（如需 legacy control-plane 兼容需显式指定）。
1. workflow init/runtime steps/commit command 改为通过 runtime adapter 构建函数生成。
1. `sync_skill_evolution_tasks.py` 与 `sync_refactor_opportunity_tasks.py` 增加 provider capability
   探测与自动降级：非支持 provider 自动强制 `dry-run`，并写入降级原因。
1. `work_tracking.tasks` 增加 `provider_capabilities/state_supported/operation_supported`。
1. runbook 词条更新为 provider-adapter 描述，减少“默认 legacy control-plane 真相”叙述。

仍待后续批次（更新）：

1. `run_agentic_workflow.py` 的 legacy-control-plane 中心编排拆分到真正 provider-agnostic control-plane service。
1. Opportunity 链路的 provider 实适配已落地，后续改为真实联调与生产化硬化（权限、字段映射、失败恢复）。
1. 旧 runtime 组件（legacy task orchestrator/legacy parallel spec runner/legacy goal synthesis adapter）进入删除窗口执行。
