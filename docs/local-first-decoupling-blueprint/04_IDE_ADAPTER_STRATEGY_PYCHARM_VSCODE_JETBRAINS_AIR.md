# 04 IDE 交互平面适配策略（PyCharm / VS Code / JetBrains Air / 其他）

最后更新：2026-03-17

## 1. 结论先行

终局设计下，`PyCharm + AI Assistant` 可以继续作为主交互平面。
同时可无痛扩展到 `JetBrains Air`、`VS Code` 和其他主流 IDE。

前提只有一个：
IDE 是“交互平面（interaction plane）”，不是“控制面真相（control-plane truth）”。

---

## 2. 统一原则

1. 任务生命周期真相只在 `ControlPlanePort`（YouTrack/GitLab provider）。
2. 规范真相只在 `Spec Plane`（OpenSpec + repo contract）。
3. 关键执行真相只在 `Runtime Plane`（Docker-first gate-critical paths）。
4. IDE 只负责交互体验和触发，不直接写绕过路径。
5. 任意 IDE 可替换，不影响主流程脚本与治理门禁。

迁移模式绑定规则：

1. `Mode-S`（单 worktree 伪多 agents）下，IDE 主要承担高频交互与证据回填。
2. `Mode-P`（多 worktrees 真多 agents）下，IDE 主要承担并行执行入口，生命周期一致性仍由同一 `ControlPlanePort` 保证。
3. 两种模式共享同一脚本入口与同一门禁，不允许为模式复制两套实现。

---

## 3. 目标能力与最小契约

每个 IDE adapter 至少满足以下能力：

1. 文件与工程读写（受仓库规则约束）。
2. 终端命令执行（调用仓库脚本，不写私有旁路）。
3. MCP profile 选择与连接（或等价能力桥）。
4. 结构化证据回填（issue 链接、artifact 路径、checkpoint/handoff）。
5. 失败可恢复（会话中断后可按 checkpoint 恢复）。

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
2. `Slash/MCP as bridge`：`/speckit.*`、MCP 命令仅是交互桥，不是新的规范语义来源。
3. `Model boundary`：`specify` CLI 可独立运行；`/speckit.*` 依赖 AI coding agent 的模型后端。
4. 若 IDE 不支持 slash 命令或模型能力不足，必须回退到 CLI 路径，而不是复制实现。

---

## 4. 支持矩阵（当前与未来）

| 平台 | 定位 | 推荐模式 | 支持策略 | 风险点 | 缓解方式 |
| --- | --- | --- | --- | --- | --- |
| PyCharm + AI Assistant | 主力 | Mode-S 起步，逐步支持 Mode-P | MCP + repo script + CLI fallback | IDE 特性升级导致行为漂移 | 固化 adapter contract + 回归用例 |
| JetBrains Air | 未来重点 | Mode-P 优先 | 复用 JetBrains 系列 adapter 语义 | 新产品 API 变动 | 通过兼容层只映射标准端口 |
| VS Code | 第一梯队 | Mode-S/Mode-P 均可 | 插件/扩展桥接到 MCP + script | 插件生态差异大 | 统一“可通过/不可通过”能力清单 |
| Cursor/Windsurf/其他 | 第二梯队 | 先 Mode-S 后 Mode-P | 适配最小端口能力 + CLI fallback | 厂商私有自动化旁路 | 禁止绕过 control-plane/runtime gates |
| CLI-only | 保底 | 双模式保底 | 直接执行标准脚本链 | 交互体验弱 | 保证脚本完整覆盖所有关键流程 |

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
2. IDE adapter 不能直接绕过 Docker-first 关键门禁。
3. IDE adapter 不能建立独立“文档真相”。

---

## 6. PyCharm、JetBrains Air、VS Code 的落地建议

---
## 6.1 PyCharm + AI Assistant（立即）

1. 继续作为默认主交互平面。
2. 强制所有任务流转命令经过统一脚本入口。
3. 每次执行记录 profile、provider、mode、evidence tag。

---
## 6.2 JetBrains Air（规划）

1. 把 Air 视为 JetBrains adapter 变体，而非新控制面。
2. 复用与 PyCharm 同一 adapter contract。
3. 先做最小可用：打开项目、跑脚本、写证据、回填任务。

---
## 6.3 VS Code（并行）

1. 定义一套“VS Code 兼容适配清单”：
   命令执行、MCP 连接、文件操作、证据回填。
2. 若插件能力不足，走 CLI bridge（不降级流程正确性）。
3. 先保证功能等价，再优化体验等价。
4. 优先验证 OpenSpec/SpecKit 的 CLI 调用链，再接 slash 命令体验层。

---

## 7. 对“其他主流 IDE”的一般化策略

不要按产品写死适配，按能力分级适配：

1. L1：可运行命令 + 可读写文件。
2. L2：可接 MCP + 可回填结构化证据。
3. L3：可做会话恢复 + 自动化编排。

准入规则：

1. 至少达到 L2 才允许进入日常协作主流程。
2. 低于 L2 只能做辅助编辑，不得承担生命周期写入。

---

## 8. IDE 适配验收门禁（新增）

每个 IDE adapter 上线前必须通过以下门禁：

1. `CP-IDE-01`：主控写入全经 `ControlPlanePort`。
2. `CP-IDE-02`：provider 切换不改 IDE 侧业务逻辑。
3. `RT-IDE-01`：关键门禁路径无 host bypass。
4. `SP-IDE-01`：规范与文档引用完整，且可追溯。
5. `REC-IDE-01`：中断后 10 分钟内恢复当前阶段与下一动作。

---

## 9. 迁移实施顺序（建议）

1. 先固化 IDE adapter contract（本文件即规格草案）。
2. 先跑通 PyCharm 基线。
3. 并行拉起 VS Code 适配。
4. 再接 JetBrains Air。
5. 最后放开“其他 IDE”按 L1/L2/L3 分级接入。

---

## 10. 明确禁止事项

1. 用某 IDE 私有插件直连任务系统并写生命周期状态。
2. 在 IDE 内部维护独立任务真相或独立文档真相。
3. 为某 IDE 单独复制一套脚本逻辑，导致治理分叉。
4. 以“体验优化”为名绕过 Docker-first/DocOS/provider 锁定门禁。

---

## 11. 与主蓝图的关系

本文件是 `02` 与 `03` 的 IDE 适配补充约束：

1. 它不改变终局架构。
2. 它确保终局架构可被多 IDE 共用。
3. 它避免“换 IDE 就重写流程”的重复造轮子问题。
