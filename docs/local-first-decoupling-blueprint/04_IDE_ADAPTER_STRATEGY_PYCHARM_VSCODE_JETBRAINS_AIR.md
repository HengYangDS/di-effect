# 04 IDE 交互平面适配策略（PyCharm / VS Code / JetBrains Air / 其他）

最后更新：2026-03-20

## 1. 结论先行

终局设计下，`PyCharm + AI Assistant` 可以继续作为主交互平面。
`VS Code` 可并行扩展；`JetBrains Air` 当前按平台受限策略接入：
在本仓当前 Windows 执行环境状态为 `aborted_no_macos_host`，
实机验收待具备 macOS lane 后再恢复。

前提只有一个：
IDE 是“交互平面（interaction plane）”，不是“控制面真相（control-plane truth）”。

---

## 2. 统一原则

1. 任务生命周期真相只在 `ControlPlanePort`（YouTrack/GitLab provider）。
1. 规范真相只在 `Spec Plane`（OpenSpec + repo contract）。
1. 关键执行真相只在 `Runtime Plane`（Docker-first gate-critical paths）。
1. IDE 只负责交互体验和触发，不直接写绕过路径。
1. 任意 IDE 可替换，不影响主流程脚本与治理门禁。

迁移模式绑定规则：

1. `Mode-S`（单 worktree 伪多 agents）下，IDE 主要承担高频交互与证据回填。
1. `Mode-P`（多 worktrees 真多 agents）下，IDE 主要承担并行执行入口，生命周期一致性仍由同一 `ControlPlanePort` 保证。
1. 两种模式共享同一脚本入口与同一门禁，不允许为模式复制两套实现。

---

## 3. 目标能力与最小契约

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

OpenSpec / SpecKit 调用约束（IDE 场景）：

1. `CLI-first`：IDE 首选触发官方 CLI 或仓库封装脚本（OpenSpec CLI、SpecKit CLI）。
1. `Slash/MCP as bridge`：`/speckit.*`、MCP 命令仅是交互桥，不是新的规范语义来源。
1. `Model boundary`：`specify` CLI 可独立运行；`/speckit.*` 依赖 AI coding agent 的模型后端。
1. 若 IDE 不支持 slash 命令或模型能力不足，必须回退到 CLI 路径，而不是复制实现。

---

## 4. 支持矩阵（当前与未来）

| 平台                   | 定位                     | 推荐模式                     | 支持策略                                                   | 风险点                     | 缓解方式                                          |
| ---------------------- | ------------------------ | ---------------------------- | ---------------------------------------------------------- | -------------------------- | ------------------------------------------------- |
| PyCharm + AI Assistant | 主力                     | Mode-S 起步，逐步支持 Mode-P | MCP + repo script + CLI fallback                           | IDE 特性升级导致行为漂移   | 固化 adapter contract + 回归用例                  |
| JetBrains Air          | 平台受限（macOS 可实机） | Mode-P 优先                  | 复用 JetBrains 系列 adapter 语义；Windows 环境仅做契约验证 | 新产品 API 变动 + 平台限制 | 通过兼容层只映射标准端口；按 Mac runbook 独立验收 |
| VS Code                | 第一梯队                 | Mode-S/Mode-P 均可           | 插件/扩展桥接到 MCP + script                               | 插件生态差异大             | 统一“可通过/不可通过”能力清单                     |
| Cursor/Windsurf/其他   | 第二梯队                 | 先 Mode-S 后 Mode-P          | 适配最小端口能力 + CLI fallback                            | 厂商私有自动化旁路         | 禁止绕过 control-plane/runtime gates              |
| CLI-only               | 保底                     | 双模式保底                   | 直接执行标准脚本链                                         | 交互体验弱                 | 保证脚本完整覆盖所有关键流程                      |

---

## 5. 参考架构（IDE 无关）

```text
IDE Client (PyCharm / Air / VS Code / Others)
  -> IDE Adapter
    -> MCP Profile / Tool Bridge
      -> Repo Scripts (run_*, check_*, maintenance_*)
        -> ControlPlanePort (YouTrack/GitLab)
        -> Spec Plane (OpenSpec/SpecKit/SpecFact)
        -> Runtime Plane (Docker-first)
        -> Doc Governance Plane (DocOS)
```

约束：

1. IDE adapter 不能直接写主控 API 绕过 `ControlPlanePort`。
1. IDE adapter 不能直接绕过 Docker-first 关键门禁。
1. IDE adapter 不能建立独立“文档真相”。

---

## 6. PyCharm、JetBrains Air、VS Code 的落地建议

---

## 6.1 PyCharm + AI Assistant（立即）

1. 继续作为默认主交互平面。
1. 强制所有任务流转命令经过统一脚本入口。
1. 每次执行记录 profile、provider、mode、evidence tag。

---

## 6.2 JetBrains Air（平台受限）

1. 把 Air 视为 JetBrains adapter 变体，而非新控制面。
1. 复用与 PyCharm 同一 adapter contract。
1. 当前状态（2026-03-20）：Air 公测可下载为 macOS，Windows/Linux 仍在计划中。
1. 本仓当前无 macOS 机器，Air 验证状态固定为 `aborted_no_macos_host`；
   Air 实机验收待条件恢复后走 Mac 独立 runbook。
1. 参考：
   - [JetBrains Air Quick Start](https://www.jetbrains.com/help/air/quick-start-with-air.html)
   - [Air Public Preview Announcement](https://blog.jetbrains.com/air/2026/03/air-launches-as-public-preview-a-new-wave-of-dev-tooling-built-on-26-years-of-experience/)

---

## 6.3 VS Code（并行）

1. 定义一套“VS Code 兼容适配清单”：
   命令执行、MCP 连接、文件操作、证据回填。
1. 若插件能力不足，走 CLI bridge（不降级流程正确性）。
1. 先保证功能等价，再优化体验等价。
1. 优先验证 OpenSpec/SpecKit 的 CLI 调用链，再接 slash 命令体验层。

---

## 7. 对“其他主流 IDE”的一般化策略

不要按产品写死适配，按能力分级适配：

1. L1：可运行命令 + 可读写文件。
1. L2：可接 MCP + 可回填结构化证据。
1. L3：可做会话恢复 + 自动化编排。

准入规则：

1. 至少达到 L2 才允许进入日常协作主流程。
1. 低于 L2 只能做辅助编辑，不得承担生命周期写入。

---

## 8. IDE 适配验收门禁（新增）

每个 IDE adapter 上线前必须通过以下门禁：

1. `CP-IDE-01`：主控写入全经 `ControlPlanePort`。
1. `CP-IDE-02`：provider 切换不改 IDE 侧业务逻辑。
1. `RT-IDE-01`：关键门禁路径无 host bypass。
1. `SP-IDE-01`：规范与文档引用完整，且可追溯。
1. `REC-IDE-01`：中断后 10 分钟内恢复当前阶段与下一动作。
1. `AIR-PLAT-01`：无 macOS 条件时标记 `aborted_no_macos_host`，不得伪造 Air 实机通过结论。

---

## 9. 迁移实施顺序（建议）

1. 先固化 IDE adapter contract（本文件即规格草案）。
1. 先跑通 PyCharm 基线。
1. 并行拉起 VS Code 适配。
1. 当前 Air 验证已中止（`aborted_no_macos_host`），待具备 macOS lane 后再按 runbook 恢复并接入主流程。
1. 最后放开“其他 IDE”按 L1/L2/L3 分级接入。

---

## 10. 明确禁止事项

1. 用某 IDE 私有插件直连任务系统并写生命周期状态。
1. 在 IDE 内部维护独立任务真相或独立文档真相。
1. 为某 IDE 单独复制一套脚本逻辑，导致治理分叉。
1. 以“体验优化”为名绕过 Docker-first/DocOS/provider 锁定门禁。

---

## 11. 与主蓝图的关系

本文件是 `02` 与 `03` 的 IDE 适配补充约束：

1. 它不改变终局架构。
1. 它确保终局架构可被多 IDE 共用。
1. 它避免“换 IDE 就重写流程”的重复造轮子问题。
