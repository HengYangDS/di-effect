# Best Landing Path (Migration Plan + Residual Cleanup + Deep Doc Governance)

- **Status**: Active
- **Last Updated**: 2026-03-20

## 目标与约束

目标：

1. 从现状迁移到“本地优先、可插拔、可切主控、无 legacy control-plane 残留”的终局。
1. 保留你允许的短暂双轨期，但双轨必须有截止点。
1. 最终删除 legacy control-plane / legacy task orchestrator / legacy parallel spec runner / legacy goal synthesis adapter 的代码与文档残留。

约束：

1. 迁移过程中持续可运行，不允许长时间停摆。
1. 每阶段有可验证证据和可回滚点。
1. 文档治理必须同步推进，不能“代码先迁，文档后补”。

迁移运行模式（全程并行定义）：

1. `Mode-S`（Single worktree）：单工作树伪多 agents，适合当前 `PyCharm + AI Assistant` 主工作模式。
1. `Mode-P`（Parallel worktrees）：多工作树真多 agents，适合高并发任务与严格隔离协作。
1. 建议执行顺序：`Mode-S` 先完成控制面与契约收敛，再逐步放量 `Mode-P`。

______________________________________________________________________

## 分阶段总览

| 阶段 | 名称              | 目标                                                                                               | 产物                                   |
| ---- | ----------------- | -------------------------------------------------------------------------------------------------- | -------------------------------------- |
| P0   | 基线冻结          | 冻结现状、定义清理边界                                                                             | 资产清单、冲突清单、阶段看板           |
| P0.5 | 能力契约冻结      | 固化 OpenSpec 边界与 repo-native drift gate，避免迁移中语义漂移                                    | 工具能力契约文档 + 门禁草案            |
| P1   | 抽象口先行        | 建立控制面端口，消除脚本直连 legacy control-plane                                                  | `ControlPlanePort` 与 provider service |
| P2   | YouTrack 主控 PoC | 验证本地 YouTrack 端到端闭环                                                                       | PoC 流水线与证据包                     |
| P3   | 短暂双轨          | 允许并行运行但只认一个主控真相                                                                     | 双轨对账报告与偏差处理                 |
| P4   | 主控锁定          | 切换到目标主控并关停另一套写路径                                                                   | 单主控锁定报告                         |
| P5   | 机会链路解耦      | discover/sync/tune 脱离 legacy control-plane 数据模型                                              | Opportunity Hub + provider sync        |
| P6   | 旧运行时残留清除  | 删除 legacy task orchestrator/legacy parallel spec runner/legacy goal synthesis adapter 代码与文档 | 删除清单 + 通过门禁                    |
| P7   | 文档深治          | DocOS 统一口径，清理冲突与失效文档                                                                 | 文档裁剪版图 + registry 收敛           |
| P8   | 终局验收          | 全面零残留与可恢复性验收                                                                           | 终局验收报告                           |

______________________________________________________________________

## 各阶段执行细则

______________________________________________________________________

## P0 基线冻结（触发即执行）

关键动作：

1. 固化关键词基线：`legacy control-plane/legacy task orchestrator/legacy parallel spec runner/legacy goal synthesis adapter/OpenSpec/DocOS/autonomy`。
1. 列出活跃面与历史归档面的边界（active vs archive）。
1. 建立“删除窗口”规则：先废弃标记，再删除。

完成标准：

1. 有统一基线文档和路径清单。
1. 团队确认“哪些文件会在终局彻底移除”。

回滚点：

1. 仅新增清单与标记，无破坏性改动，可直接回滚提交。

______________________________________________________________________

## P0.5 能力契约冻结（条件达成即冻结）

关键动作：

1. 固化 OpenSpec 与 repo-native drift gate 的输入、输出、调用路径、禁行模式。
1. 明确 `CLI-first + MCP-thin-bridge` 规则，并写入 runbook/脚本注释。
1. 冻结“术语映射表”：工具本体、仓库目录约定、适配层契约三者不得混称。

完成标准：

1. 形成单一权威契约文档并纳入文档门禁。
1. 新增脚本不再出现“工具名词=仓库目录=控制面语义”的混写。

回滚点：

1. 契约文档以增量提交，不影响现有执行链。

______________________________________________________________________

## P1 抽象口先行（接口收敛驱动）

关键动作：

1. 新建 `control_plane` 端口层与 provider service。
1. 把 [`scripts/run/run_agentic_workflow.py`](../../../scripts/run/run_agentic_workflow.py) 的任务写操作改走端口。
1. 保留旧路径但加 deprecated 日志，不再新增直接调用 legacy control-plane API 的代码。

完成标准：

1. 任意 workflow 通过统一端口写任务。
1. legacy control-plane 仅作为兼容 provider，不再作为默认执行路径。

回滚点：

1. 保留旧逻辑 feature flag，出现严重故障可临时回退到旧 provider。

______________________________________________________________________

## P2 YouTrack 主控 PoC（证据驱动）

关键动作：

1. 用 [`tools/youtrack/docker-compose.youtrack.yml`](../../../tools/youtrack/docker-compose.youtrack.yml) 启动本地 YouTrack。
1. 基于 [`tools/mcp/mcp.youtrack.shared.example.json`](../../../tools/mcp/mcp.youtrack.shared.example.json) 和 bootstrap 脚本跑通“创建任务-状态流转-证据回写-关闭”闭环。
1. 以 6+2 席位角色矩阵跑一次最小协同流程（coord/spec/design/build/verify/ship）。

完成标准：

1. 本地单机可完整闭环，无 legacy control-plane 必要依赖。
1. 每一步有证据（issue id、状态变更、artifact 链接）。

回滚点：

1. PoC 独立分支运行，不影响主线任务系统。

______________________________________________________________________

## P3 短暂双轨（阈值驱动短窗）

关键动作：

1. 双轨期只允许一个 `master_provider` 写生命周期状态。
1. 另一个系统仅允许 mirror/adapter 同步。
1. 每次关键变更后输出对账：状态、优先级、负责人、证据链接是否一致。

完成标准：

1. 稳定窗口样本数达到 `required_runs` 且对账误差始终在阈值内。
1. 无双写冲突、无回环同步。

回滚点：

1. 双轨配置可一键降级为单轨。

______________________________________________________________________

## P4 主控锁定（门禁驱动）

关键动作：

1. 在策略中显式锁定 `single_master`（默认建议 YouTrack，本地优先）。
1. 禁止非主控写生命周期；违反即 gate fail。
1. 更新工作流脚本、runbook、MCP profile 的主控声明。

主控默认切换动作（GitLab -> YouTrack）：

1. 修改 [`.config/tooling/repo/work_tracking.toml`](../../../.config/tooling/repo/work_tracking.toml)：`[defaults].provider` 从 `gitlab` 切到 `youtrack`。
1. 同文件 `[control_plane].single_master` 从 `gitlab` 切到 `youtrack`，并把 `gitlab` 置入 `adapter_only`。
1. 重新执行 provider readiness + single-master lock + adapter-only gate，并附证据归档。

完成标准：

1. 单主控锁定检查全绿。
1. 适配端无越权写操作。
1. `Mode-S` 与 `Mode-P` 两类执行入口均通过同一主控门禁。

回滚点：

1. 保留上一版本策略文件，可快速切回。

______________________________________________________________________

## P5 机会链路解耦（链路收敛驱动）

关键动作：

1. 统一 `discover_*` 输入来源到 `var/system/chronicle.jsonl`。
1. 改造 `sync_*`，移除 `di_effect_cli.agents.commands.tasks` 直接调用。
1. 建立 `opportunity -> control_plane_port` 同步模块。

完成标准：

1. 机会发现仍可运行。
1. 任务落地可写 YouTrack/GitLab，不依赖 legacy control-plane。

回滚点：

1. 保留只读发现脚本，关闭 apply 模式即可止损。

______________________________________________________________________

## P6 旧运行时残留清除（零残留驱动）

关键动作：

1. 删除 [`tools/agentic/`](../../../tools/agentic/README.md) 中 legacy task orchestrator/legacy parallel spec runner/legacy goal synthesis adapter 服务与镜像层。
1. 删除相关检查器 token 要求。
1. 删除脚本与文档中的对应描述与引用。

完成标准：

1. 关键字扫描在活跃面为零。
1. 运行时门禁与主流程不再引用旧组件。

回滚点：

1. 删除前保留 tagged release，必要时可短期回退版本。

______________________________________________________________________

## P7 文档深治（冲突归零驱动）

关键动作：

1. 文档分级：`authoritative / operational / archive`。
1. 同主题多文档冲突裁决，保留一份权威文档，其他做 deprecate 后删除。
1. 全量重跑 DocOS：registry/contracts/uniqueness/format/link。
1. 清理“概念词误用”：明确区分工具能力与仓库规范。

完成标准：

1. 同一主题只有一个权威入口。
1. 文档门禁全绿，冲突清单归零。

回滚点：

1. 删除动作按批次提交，批次可独立回滚。

______________________________________________________________________

## P8 终局验收（门禁全绿驱动）

关键动作：

1. 执行零残留扫描。
1. 执行主控切换演练（YouTrack -> GitLab -> YouTrack 或反向）。
1. 执行“新会话 10 分钟恢复”演练。
1. 输出终局验收包并冻结架构基线。

完成标准：

1. 零残留达标。
1. 可恢复性和可切换性达标。
1. 所有关键 gates 达标。

执行状态：

1. 已完成。终局验收证据见
   [`bp-016-acceptance-closeout-and-baseline-freeze.md`](./bp-016-acceptance-closeout-and-baseline-freeze.md)。

______________________________________________________________________

## 废弃标记与删除窗口规则

统一规则：

1. `N` 版本：加 `DEPRECATED` 标记并给替代路径。
1. `N+1` 版本：移除旧实现（代码+文档+脚本入口）。
1. `N+2` 版本：清理兼容分支、检查器 allowlist、无主引用。

废弃标记模板（建议）：

```text
[DEPRECATED][REMOVE_IN: <version/date>]
replacement: <new_path_or_command>
owner: <team_or_role>
```

______________________________________________________________________

## 最终“无残留”清理清单（重点）

______________________________________________________________________

## 代码与脚本面

必须处理的核心路径（示例，不限于此）：

1. [`packages/di-effect-cli/src/di_effect_cli/agents/`](../../../packages/di-effect-cli/src/di_effect_cli/agents/)（legacy control-plane 核心实现）
1. [`packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/agents.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/agents.py)
1. [`scripts/run/run_agentic_workflow.py`](../../../scripts/run/run_agentic_workflow.py)（去 legacy-control-plane 中心化）
1. [`scripts/maintenance/sync_skill_evolution_tasks.py`](../../../scripts/maintenance/sync_skill_evolution_tasks.py)（去 legacy control-plane task API 直调）
1. [`scripts/maintenance/sync_refactor_opportunity_tasks.py`](../../../scripts/maintenance/sync_refactor_opportunity_tasks.py)（同上）
1. [`scripts/maintenance/generate_agentic_visual_dashboard.py`](../../../scripts/maintenance/generate_agentic_visual_dashboard.py)（去 legacy task orchestrator/legacy control-plane/legacy parallel spec runner 叙事）
1. [`.config/tooling/agents/profiles/README.md`](../../../.config/tooling/agents/profiles/README.md)（legacy control-plane 命名与语义重构）

______________________________________________________________________

## 工具运行时面

必须处理：

1. [`tools/agentic/Dockerfile`](../../../tools/agentic/Dockerfile)（移除 legacy 外部工具编排相关 stage）
1. [`tools/agentic/docker-compose.agentic-tools.yml`](../../../tools/agentic/docker-compose.agentic-tools.yml)（移除对应 service）
1. [`scripts/checks/check_agentic_toolchain_runtime.py`](../../../scripts/checks/check_agentic_toolchain_runtime.py)（更新 required/forbidden token）
1. [`.config/env/tools/.env.tools.example`](../../../.config/env/tools/.env.tools.example)（清理旧组件变量）

______________________________________________________________________

## 文档面

必须处理：

1. [`docs/guides/reference/archive/control-plane-unified-operating-baseline.md`](../../guides/reference/archive/control-plane-unified-operating-baseline.md)（下沉为 superseded archive，并移除活跃入口引用）
1. `docs/planning/cutover/*` 中涉及 legacy task orchestrator/legacy parallel spec runner/legacy goal synthesis adapter/legacy control-plane 的条目
1. [`scripts/README.md`](../../../scripts/README.md)、
   [`tools/README.md`](../../../tools/README.md) 等入口文档中的旧机制描述
1. skills 文档中历史 legacy control-plane 别名路径与命名残留（如 `skills/di-effect-control_plane-coordination/*`）

______________________________________________________________________

## 文档深度治理方案（重点回答“当前文档混乱”）

治理原则：

1. 一主题一权威文档。
1. 权威文档必须有版本、责任人、生效范围、冲突裁决。
1. 规划文档不是永久堆积物，阶段结束即归档或删除。

治理动作：

1. 建立“文档冲突矩阵”：主题、当前权威、冲突文档、处理动作。
1. 对“未实现/自相矛盾”文档执行三分法：
   `修正`（仍有效） / `废弃`（短期保留） / `删除`（已无价值）。
1. 使用 DocOS 批次执行，不做大爆炸改动。
1. 每批必须带 evidence 和回滚说明。

______________________________________________________________________

## 验收与门禁（终局）

建议的终局门禁：

1. 控制面门禁：单主控、adapter-only、provider readiness。
1. 运行时门禁：Docker-first 关键路径不可绕过。
1. 文档门禁：DocOS contracts/registry/uniqueness/format 全绿。
1. 残留门禁：活跃面关键词为零。

建议扫描命令（示意）：

```powershell
git grep -n -I -E "<legacy-token-bundle>" -- packages scripts tools docs skills .config
```

预期：返回 0 命中（活跃面）。

______________________________________________________________________

## 风险与应对

主要风险：

1. 迁移期双轨导致状态偏差。
1. 文档清理过快导致知识断层。
1. 机会引擎改造后短期噪声上升。
1. 团队习惯 legacy-control-plane 命令，切换有学习曲线。

应对策略：

1. 双轨仅限短窗，且每次关键变更后必须对账。
1. 删除前先打废弃标记并给替代路径。
1. 先改同步端口，再调评分策略。
1. 保留 runbook 迁移页与命令映射表。

______________________________________________________________________

## 终局判定（硬性）

只有同时满足以下条件，才算“迁移完成”：

1. 主控切换可配置化，且切换不改业务脚本。
1. legacy control-plane/legacy task orchestrator/legacy parallel spec runner/legacy goal synthesis adapter 在活跃代码和活跃文档中清零。
1. OpenSpec/repo-native drift gate/DocOS 的职责边界稳定且可执行。
1. Docker-first 关键路径仍完整可用。
1. 新会话可在 10 分钟内恢复上下文并继续执行。
