# 01 现状全景（说人话）

- **Status**: Active
- **Last Updated**: 2026-03-24

最后更新：2026-03-17

## 1. 一句话结论

当前仓库不是“单一架构”，而是“多套机制叠加”：
`GitLab/YouTrack/local-control-plane` 并存、`OpenSpec(工具)` 与 `openspec/{specs,changes,decisions}(仓库约定)` 混用、`DocOS` 与多份规划并行、`Docker-first` 与本地捷径并存、机会挖掘与历史控制面事件流强耦合。

这导致三个后果：

1. 名词很多，但边界不清，团队对“谁是主控”认知不一致。
1. 迁移成本高，因为关键脚本仍有 legacy-control-plane 实现耦合。
1. 文档互相覆盖、互相冲突，治理成本持续上升。

---

## 2. 机制层全景（非 DI-Effect 主体代码以外）

| 机制域                                                                             | 当前实现（事实）                                                     | 关键证据文件                                                                                                                | 当前问题                                                                                                   |
| ---------------------------------------------------------------------------------- | -------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| 工作控制面                                                                         | 策略默认 `gitlab` 单主控，但允许 `youtrack`/`control_plane`          | `.config/tooling/repo/work_tracking.toml`                                                                                   | “单主控”与“多 provider 并存”同时存在，认知容易分裂                                                         |
| Provider 锁定                                                                      | 有单主控校验与 adapter-only 机制                                     | `scripts/checks/check_work_tracking_control_plane_lock.py`                                                                  | 规则已稳定，但历史控制面叙事残留仍需继续清理                                                               |
| 流程主入口                                                                         | `run_agentic_workflow` 已采用 provider/runtime 解耦编排              | `scripts/run/run_agentic_workflow.py`                                                                                       | 主路径已中性化，仍需持续清理历史描述与兼容痕迹                                                             |
| legacy 控制面核心实现                                                              | 独立 CLI+状态+事件+任务板体系                                        | `packages/di-effect-cli/src/di_effect_cli/agents/*`                                                                         | 与“去自造轮子”方向冲突，维护面过大                                                                         |
| 机会挖掘                                                                           | 发现脚本读 `var/tools/agents/events.log`，并通过统一任务适配端口落地 | `scripts/maintenance/discover_*`, `sync_*`                                                                                  | 自动演进链路仍受历史事件模型影响，需继续解耦                                                               |
| OpenSpec 约束                                                                      | 由自定义检查脚本定义 front matter/section/layout 规则                | `scripts/checks/check_spec_deltas.py`                                                                                       | 把“OpenSpec 工具能力”与“仓库目录规范”混为一体                                                              |
| OpenSpec 工具运行时                                                                | 在 `tools/agentic` 容器里装 `@fission-ai/openspec`                   | `tools/agentic/Dockerfile`                                                                                                  | 工具存在，但治理逻辑主要在本地自定义脚本                                                                   |
| legacy parallel spec runner/legacy task orchestrator/legacy goal synthesis adapter | 作为 agentic runtime 组件存在于 compose 与检查器                     | `tools/agentic/docker-compose.agentic-tools.yml`, `scripts/checks/check_agentic_toolchain_runtime.py`                       | 与“最终无 legacy task orchestrator/legacy parallel spec runner/legacy goal synthesis adapter 残留”目标冲突 |
| Docker-first 运行时                                                                | 自治调度、门禁、执行边界都已制度化                                   | `.config/tooling/repo/execution_boundary.toml`, `scripts/checks/check_execution_boundary.py`                                | 边界强，但与工作控制面、文档治理面的耦合点仍多                                                             |
| DocOS 文档治理                                                                     | 有批次化 rollout、registry 同步、contracts/uniqueness 检查           | `scripts/run/run_docos_rollout.py`, `scripts/docs/generate_ssot_views.py`                                                   | 治理能力强，但规划文档长期并行导致叙事噪声                                                                 |
| 多 agent 角色编排                                                                  | 已有 6+2 席位模板（1 human + 1 coordinator + 6 core + 2 expansion）                                | `.config/tooling/agents/team/role-matrix.template.json`                                                                     | 角色模型成熟，但和 legacy coordination skill 绑定仍重                                                      |
| YouTrack 本地化                                                                    | 已有本地 docker compose、MCP overlay、bootstrap 脚本                 | `tools/youtrack/docker-compose.youtrack.yml`, `mcp.youtrack.shared.json`, `scripts/ops/bootstrap_agentic_team_workspace.py` | 能跑通，但还不是唯一主控路径                                                                               |

---

## 3. 用户关切点的事实核对

### 3.1 “OpenSpec 是规范名词还是工具能力？”

现在两者混在一起了：

1. 仓库把 `openspec/{specs,changes,decisions}` 统称为 OpenSpec 面。
1. 同时又在容器里安装 OpenSpec CLI 工具。
1. 真正的强约束（metadata/section/layout）主要由本仓库 `check_spec_deltas.py` 自定义实现，而不是直接由外部 OpenSpec 工具统一提供。

这就是你指出的误导来源：同一个词，指代了两层不同对象。

### 3.2 “是否还保留外部 drift adapter？”

现状是“历史竞品 SDD 工具已移除，drift 治理收敛到仓库内门禁与证据链”：

1. 历史竞品 SDD 工具已根据 DEC-08 从项目工具链移除，不再作为现行能力。
1. 活动链路已移除外部 drift adapter 执行面（runtime/MCP/probe）。
1. 端到端主流程目标是 OpenSpec + repo-native gate 的单一可验证闭环。

### 3.3 “YouTrack 10 席位是否能覆盖 legacy control-plane？”

从仓库现有资产看，技术上可行：

1. 已有 YouTrack 本地容器化启动路径。
1. 已有 YouTrack MCP overlay。
1. 已有 10 席位角色矩阵模板。

真正阻力不是“能不能跑起来”，而是“脚本和自动化链路是否彻底去 legacy control-plane 耦合”。

### 3.4 “当前默认主控”与“目标默认主控”是两件事

当前仓库事实（As-Is）：

1. `.config/tooling/repo/work_tracking.toml` 中 `[defaults].provider = "gitlab"`。
1. 同文件 `single_master = "gitlab"`，`youtrack` 处于 `adapter_only`。
1. 也就是说，今天的生命周期权威源是 GitLab，不是 YouTrack。

目标状态（To-Be）：

1. 迁移完成后可切到 `single_master = "youtrack"`，满足“本地优先”策略。
1. GitLab 转为 adapter/mirror（或按策略作为协作端），不再拥有生命周期权威。

主控切换前置条件（必须同时满足）：

1. `ControlPlanePort` 已落地，workflow 脚本无 provider 直连。
1. 双轨窗口对账连续达标（状态/优先级/负责人/证据链接一致性达阈值）。
1. provider readiness、single-master lock、adapter-only gate 全绿。

---

## 4. 定量基线（当前仓库关键词覆盖规模）

统计日期：2026-03-17（`git grep` 全仓）

| 关键词                                    | 命中文件数 |
| ----------------------------------------- | ---------- |
| `legacy control-plane token family`       | 104        |
| `legacy task orchestrator/task-master-ai` | 26         |
| `legacy parallel spec runner token family`| 20         |
| `OpenSpec/openspec`                       | 43         |
| `DocOS/docos`                             | 28         |
| `legacy projection token`                 | 29         |
| `legacy goal-synthesis token family`      | 13         |
| `YouTrack/youtrack`                       | 47         |
| `GitLab/gitlab`                           | 143        |
| `autonomy`                                | 100        |
| `Docker-first`                            | 46         |

补充观察：

1. legacy control-plane 分布最重的目录是 `packages/`（核心实现层），其次 `scripts/` 与 `skills/`。
1. legacy task orchestrator/legacy parallel spec runner/legacy goal synthesis adapter 主要集中在 `tools/agentic`、`docs/planning`、部分检查脚本。
1. DocOS 已进入运行层（脚本+配置），不是“只在文档里提”。

---

## 5. 为什么现在状态不合理（深层）

### 5.1 架构层

1. “控制面抽象”与“实现耦合”并存：策略文件写可插拔，执行脚本写死 legacy control-plane。
1. “工具复用”与“自定义重实现”并存：OpenSpec 被口头复用，但关键约束仍散落在本地脚本。
1. “单主控原则”与“多体系历史残留”并存：GitLab、YouTrack、legacy control-plane 的语义边界没有收敛成单一代码路径。

### 5.2 运维层

1. Docker-first 边界治理成熟，但与任务治理、文档治理、机会引擎之间缺统一事件契约。
1. 自动演进链路（discover/sync/tune）可用，但“任务落地”强依赖 legacy backlog 结构。

### 5.3 文档层

1. 规划文档层级多、数量大、叙述重复。
1. 同一概念在不同文档用法不一致（最典型是 OpenSpec/控制面主控语义）。
1. 缺少一份“当前事实 vs 目标终局”的唯一解释文档，导致执行中不断回到口头澄清。

---

## 6. 现状结论（迁移前提）

要走向你要求的终局（本地优先、可插拔、可切主控、无 legacy control-plane/legacy task orchestrator/legacy parallel spec runner/legacy goal synthesis adapter 残留），必须先接受三个现实：

1. 这不是“替换一个任务板”问题，而是“六个机制面的解耦重排”。
1. 可短暂双轨，但双轨期必须有严格边界和明确删残窗口。
1. 先做抽象口（port/provider/event contract），再做工具替换；否则只会从一个硬编码换到另一个硬编码。
