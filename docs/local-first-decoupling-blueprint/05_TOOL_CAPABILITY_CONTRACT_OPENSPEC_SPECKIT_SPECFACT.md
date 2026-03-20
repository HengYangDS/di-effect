# 05 工具能力契约（OpenSpec / SpecKit / SpecFact）

最后更新：2026-03-20

## 1. 目的

本文件只回答一件事：
`OpenSpec`、`SpecKit`、`SpecFact` 在本项目中的“工具能力边界”到底是什么，以及如何调用，避免把“工具本体”与“仓库命名约定”混为一体。

---

## 2. 定义与边界

1. 工具本体：上游官方或外部分发的 CLI/命令能力。
1. 仓库约定：本仓库内部目录、脚本、门禁规则（repo-local contract）。
1. 适配层：把工具本体接到本仓流程的桥接代码（adapter/wrapper）。
1. 禁止混称：不得把“仓库目录名”直接写成“工具官方能力”。

---

## 3. 能力总览

| 工具     | 本体形态                                        | 在本项目中的角色                                         | 非角色（不负责）                                         |
| -------- | ----------------------------------------------- | -------------------------------------------------------- | -------------------------------------------------------- |
| OpenSpec | CLI + 官方工具集成文档                          | 规范生命周期语义与结构化操作（init/validate/archive 等） | 不负责本仓任务主控、不负责 legacy control-plane 兼容逻辑 |
| SpecKit  | CLI（`specify`）+ AI agent slash commands       | 规范草案与工作流模板加速                                 | 不负责控制面真相、不负责替代 OpenSpec 语义               |
| SpecFact | 外部 CLI/适配器（本仓为 optional adapter 模式） | 输出或消费 drift 报告，驱动治理任务同步                  | 不负责任务系统主控、不负责文档控制面                     |

关键结论：

1. 三者都不是“常驻服务主控”；核心形态是本地可调用命令能力。
1. Docker 只是可选封装载体，不改变能力归属。
1. 本仓 `specs/changes/decisions` 是治理目录约定，不是 OpenSpec 官方目录本体。

---

## 4. 输入输出契约

---

## 4.1 OpenSpec

输入：

1. 仓库路径与规范上下文。
1. OpenSpec 约定目录（官方默认为 `openspec/...`）。

输出：

1. 结构化规范资产（changes/specs/tasks 等）。
1. 校验状态（通过/失败 + 诊断信息）。

本仓适配规则：

1. 允许保留 repo-local 目录（`specs/changes/decisions`），但必须显式声明为“映射层”。
1. 自定义检查脚本仅补仓库特定约束，不得重写完整 OpenSpec 语义。

---

## 4.2 SpecKit

输入：

1. `specify` CLI 参数与模板上下文。
1. AI coding agent 上下文（仅在 `/speckit.*` 场景需要）。

输出：

1. 规范草案、计划或任务模板。
1. 供后续 OpenSpec/仓库门禁继续校验的文档骨架。

依赖边界：

1. `specify` CLI 路径可独立运行（本地/容器均可）。
1. `/speckit.*` 路径依赖 AI coding agent 的模型后端，不等价于纯 CLI。

---

## 4.3 SpecFact

输入：

1. 代码与规范差异信号（或上游 drift 结果）。
1. 本仓约定的 drift 报告路径（如 `var/artifacts/specfact/drift_report.json`）。

输出：

1. drift 发现结果（finding/severity/owner 等）。
1. 同步结果产物（如 `drift_issue_sync.json`），供控制面入库。

本仓现状边界：

1. `specfact` 为 optional adapter，是否强制由环境变量与门禁决定。
1. 主流程消费“报告契约”，而不是把 SpecFact 内部实现细节写进业务脚本。

---

## 5. 调用路径契约（强制）

1. `CLI-first`：默认用官方 CLI 或仓库封装脚本调用工具能力。
1. `MCP-thin-bridge`：MCP 仅做调用桥，不扩展或改写工具语义。
1. `IDE/Slash optional`：slash 命令是交互层增强，不是唯一执行路径。
1. `No wheel reinvention`：禁止在仓库脚本里重造 OpenSpec/SpecKit/SpecFact 的主语义引擎。

---

## 5.1 官方调用工作流（执行口径）

本仓调用顺序必须是“官方能力优先，仓库适配补差”：

1. OpenSpec：
   先调用官方 CLI（`openspec` 或 `npx @fission-ai/openspec`）执行 `init/validate`。
1. SpecKit：
   先调用 `specify` CLI（`uvx ... specify`）生成草案；`/speckit.*` 仅在 AI agent 场景作为交互增强。
1. SpecFact：
   通过本仓 adapter 脚本消费/同步 drift 报告，不读取其私有实现字段作为跨系统协议。
1. MCP：
   只负责桥接 CLI 或 adapter，不得把工具语义重新发明为 MCP 私有协议。

执行示例（最小链路）：

```powershell
openspec --help
uvx --from git+https://github.com/github/spec-kit.git specify --help
python -m scripts.maintenance.sync_specfact_drift_gitlab --help
```

---

## 6. 运行环境契约（Host vs Docker）

| 场景                          | Host 允许      | Docker 必须     | 说明                         |
| ----------------------------- | -------------- | --------------- | ---------------------------- |
| 日常规范编辑与草案迭代        | 是             | 否              | 开发效率优先                 |
| 发布前统一门禁与回归          | 仅豁免模式     | 是              | 保持确定性与可审计性         |
| 控制面同步（YouTrack/GitLab） | 是             | 建议            | 可本地联调，正式流程走门禁链 |
| 漂移治理 apply                | dry-run 可本地 | 正式 apply 建议 | 避免错误写入主控             |

---

## 7. 非目标与禁行模式

非目标：

1. 不把 OpenSpec/SpecKit/SpecFact 变成新的任务主控系统。
1. 不让任何 IDE 插件直连任务系统绕过 `ControlPlanePort`。
1. 不在文档中把“目录结构”冒充“官方工具语义”。

禁行模式（发现即修）：

1. 脚本直接写死 provider API，绕过控制面端口。
1. 把 repo-local 目录命名说成 OpenSpec 官方目录。
1. 只支持 `/speckit.*` 不提供 CLI 回退路径。
1. 把 SpecFact 私有字段当成跨系统稳定协议。
1. 为某 IDE 复制一套独立规范引擎。

---

## 8. 验收命令与检查清单

命令（最小集）：

```powershell
# OpenSpec 能力可达
openspec --help

# SpecKit CLI 能力可达（推荐使用 uvx）
uvx --from git+https://github.com/github/spec-kit.git specify --help

# 本仓规范补差检查可达
python -m scripts.checks.check_spec_deltas

# SpecFact 适配链路可达（以本仓脚本为准）
python -m scripts.maintenance.sync_specfact_drift_gitlab --help
```

验收清单：

1. 三个工具均可通过 CLI 路径被调用。
1. IDE 不可用时，主流程仍可通过 CLI 完成。
1. 文档中已明确“官方工具目录/语义”与“仓库目录约定”的边界。
1. 控制面、规范面、漂移面之间通过契约交互，而非硬编码直连。
1. `Mode-S` 与 `Mode-P` 均遵守同一工具能力契约。

---

## 8.1 单一验收包（推荐入口）

为避免分散执行命令与手工归因，统一使用以下入口生成“单文件证据包”：

```powershell
python -m scripts.run.run_spec_toolchain_probe --report-json var/artifacts/specs/spec_toolchain_probe.live.json
```

证据包契约（核心字段）：

1. `summary`：`status/required_failures/optional_failures/failed_labels`
1. `steps[*].failure_category`：失败分类（`tool_unavailable/permission_or_auth/network_or_runtime/command_failed`）
1. `steps[*].remediation`：逐步骤修复建议
1. `diagnostics`：本机执行上下文（python、platform、repo_root）
1. `next_actions`：跨步骤去重后的可执行修复清单

执行口径：

1. 先看 `summary.status` 判断是否阻塞。
1. 再按 `failed_labels -> failure_category -> remediation` 定位根因与修复动作。
1. 修复后重跑同一命令，保留新的 `report-json` 作为对照证据。

---

## 9. 参考来源

官方来源：

1. [OpenSpec](https://openspec.dev/)
1. [OpenSpec 仓库](https://github.com/Fission-AI/OpenSpec)
1. [OpenSpec Getting Started](https://github.com/Fission-AI/OpenSpec/blob/main/docs/getting-started.md)
1. [OpenSpec CLI](https://github.com/Fission-AI/OpenSpec/blob/main/docs/cli.md)
1. [OpenSpec Supported Tools](https://github.com/Fission-AI/OpenSpec/blob/main/docs/supported-tools.md)
1. [SpecKit 仓库](https://github.com/github/spec-kit)
1. [SpecKit Installation](https://github.github.com/spec-kit/installation.html)
1. [SpecKit Quickstart](https://github.github.com/spec-kit/quickstart.html)
1. [SpecKit Upgrade](https://github.github.com/spec-kit/upgrade.html)

仓库事实：

1. `scripts/checks/check_spec_deltas.py`（repo-local 规范补差检查）
1. `scripts/maintenance/sync_specfact_drift_gitlab.py`（SpecFact 报告同步）
1. `tools/agentic/Dockerfile`（工具容器化封装）
1. `tools/agentic/docker-compose.agentic-tools.yml`（工具运行时编排）
1. `.config/tooling/repo/work_tracking.toml`（主控策略）
1. `.config/tooling/repo/execution_boundary.toml`（Docker-first 边界）
