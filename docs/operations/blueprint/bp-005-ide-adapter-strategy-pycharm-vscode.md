# IDE Interaction Plane Adaptation Strategy (PyCharm / VS Code / Others)

- **Status**: Active
- **Last Updated**: 2026-03-21

## 结论先行

终局设计下，`PyCharm + AI Assistant` 继续作为主交互平面，`VS Code` 作为并行适配平面。

本轮已移除该专项路线，不再作为当前蓝图执行输入。

前提只有一个：
IDE 是“交互平面（interaction plane）”，不是“控制面真相（control-plane truth）”。

______________________________________________________________________

## 统一原则

1. 任务生命周期真相只在 `ControlPlanePort`（YouTrack/GitLab provider）。
1. 规范真相只在 `Spec Plane`（OpenSpec 原生目录 + 官方 CLI 语义）。
1. 关键执行真相只在 `Runtime Plane`（Docker-first gate-critical paths）。
1. IDE 只负责交互触发，不直接写绕过路径。
1. 任意 IDE 可替换，不影响主流程脚本与治理门禁。

迁移模式绑定规则：

1. `Mode-S`（单 worktree 伪多 agents）下，IDE 主要承担高频交互与证据回填。
1. `Mode-P`（多 worktrees 真多 agents）下，IDE 主要承担并行执行入口，生命周期一致性仍由同一 `ControlPlanePort` 保证。
1. 两种模式共享同一脚本入口与同一门禁，不允许为模式复制两套实现。

______________________________________________________________________

## 目标能力与最小契约

每个 IDE adapter 至少满足以下能力：

1. 文件与工程读写（受仓库规则约束）。
1. 终端命令执行（调用仓库脚本，不写私有旁路）。
1. MCP profile 选择与连接（或等价能力桥）。
1. 结构化证据回填（issue 链接、artifact 路径、checkpoint/handoff）。
1. 失败可恢复（会话中断后可按 checkpoint 恢复）。

建议统一契约接口（示意）：

```text
IDEAdapterPort
  - open_project_context()
  - run_repo_command()
  - run_mcp_profile()
  - collect_evidence()
  - push_handoff()
```

OpenSpec 调用约束（IDE 场景）：

1. `CLI-first`：IDE 首选触发官方 CLI 或仓库封装脚本（OpenSpec CLI）。
1. `Slash/MCP as bridge`：slash 命令（`/opsx:*`）与 MCP 命令仅是交互桥，不是新的规范语义来源。
1. 若 IDE 不支持 slash 命令或模型能力不足，必须回退到 CLI 路径，而不是复制实现。

______________________________________________________________________

## 支持矩阵（当前）

| 平台                   | 定位     | 推荐模式                     | 支持策略                         | 风险点                   | 缓解方式                             |
| ---------------------- | -------- | ---------------------------- | -------------------------------- | ------------------------ | ------------------------------------ |
| PyCharm + AI Assistant | 主力     | Mode-S 起步，逐步支持 Mode-P | MCP + repo script + CLI fallback | IDE 特性升级导致行为漂移 | 固化 adapter contract + 回归用例     |
| VS Code                | 第一梯队 | Mode-S/Mode-P 均可           | 插件/扩展桥接到 MCP + script     | 插件生态差异大           | 统一“可通过/不可通过”能力清单        |
| Cursor/Windsurf/其他   | 第二梯队 | 先 Mode-S 后 Mode-P          | 适配最小端口能力 + CLI fallback  | 厂商私有自动化旁路       | 禁止绕过 control-plane/runtime gates |
| CLI-only               | 保底     | 双模式保底                   | 直接执行标准脚本链               | 交互体验弱               | 保证脚本完整覆盖所有关键流程         |

______________________________________________________________________

## 参考架构（IDE 无关）

```text
IDE Client (PyCharm / VS Code / Others)
  -> IDE Adapter
    -> MCP Profile / Tool Bridge
      -> Repo Scripts (run_*, check_*, maintenance_*)
        -> ControlPlanePort (YouTrack/GitLab)
        -> Spec Plane (OpenSpec CLI + repo spec checks)
        -> Runtime Plane (Docker-first)
        -> Doc Governance Plane (DocOS)
```

约束：

1. IDE adapter 不能直接写主控 API 绕过 `ControlPlanePort`。
1. IDE adapter 不能直接绕过 Docker-first 关键门禁。
1. IDE adapter 不能建立独立“文档真相”。

______________________________________________________________________

## PyCharm + AI Assistant 落地建议

1. 继续作为默认主交互平面。
1. 强制所有任务流转命令经过统一脚本入口。
1. 每次执行记录 profile、provider、mode、evidence tag。

______________________________________________________________________

## AI Assistant `/` 触发链路说明（本轮打通）

为何之前不能在会话框里直接 `/` 触发 OpenSpec：

1. JetBrains AI Assistant 的 `/` 命令来自“已安装并启用的 MCP 工具列表”，不是自动识别仓库脚本。
1. 旧配置里没有专门暴露 OpenSpec 的 MCP server，因此不会出现对应 `/` 命令。

本轮打通项：

1. 新增 MCP server：`openspec`。
1. 新增可触发工具：`openspec`、`spec_bridge_status`、`spec_toolchain_probe`。
1. 默认 MCP server 列表已加入 `openspec`。

本地安装/刷新（PyCharm AI Assistant）命令：

```powershell
python -m di_effect_tooling.mcp install --profile default
python -m di_effect_tooling.mcp smoke --use-ai-config
```

如果当前会话里看不到 spec 工具，按以下顺序排查：

1. `python -m di_effect_tooling.mcp doctor --json`
1. `python -m di_effect_tooling.mcp list`
1. 在 AI Assistant 会话里输入 `/mcp`，确认 `openspec` 是否存在且包含 `openspec`、`spec_bridge_status`、`spec_toolchain_probe`
1. 若配置刚更新：新建 AI Assistant 会话或重启 IDE（现有会话通常不会热加载新增 MCP server）
1. 说明：该前端模式的顶层 slash 命令通常只显示 `/mcp`、`/skills`、`/status` 等系统命令；具体 MCP 工具通过 `/mcp` 入口展示

______________________________________________________________________

## 对“其他主流 IDE”的一般化策略

不要按产品写死适配，按能力分级适配：

1. L1：可运行命令 + 可读写文件。
1. L2：可接 MCP + 可回填结构化证据。
1. L3：可做会话恢复 + 自动化编排。

准入规则：

1. 至少达到 L2 才允许进入日常协作主流程。
1. 低于 L2 只能做辅助编辑，不得承担生命周期写入。

______________________________________________________________________

## IDE 适配验收门禁

每个 IDE adapter 上线前必须通过以下门禁：

1. `CP-IDE-01`：主控写入全经 `ControlPlanePort`。
1. `CP-IDE-02`：provider 切换不改 IDE 侧业务逻辑。
1. `RT-IDE-01`：关键门禁路径无 host bypass。
1. `SP-IDE-01`：规范与文档引用完整，且可追溯。
1. `REC-IDE-01`：中断后 10 分钟内恢复当前阶段与下一动作。

______________________________________________________________________

## 与主蓝图的关系

本文件是 `02` 与 `03` 的 IDE 适配补充约束：

1. 它不改变终局架构。
1. 它确保终局架构可被多 IDE 共用。
1. 它避免“换 IDE 就重写流程”的重复造轮子问题。
