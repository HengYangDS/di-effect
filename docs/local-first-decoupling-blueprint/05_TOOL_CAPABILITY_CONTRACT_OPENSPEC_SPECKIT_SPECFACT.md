# 05 工具能力契约（OpenSpec / SpecKit / SpecFact）

最后更新：2026-03-17

## 1. 目的

本文件只回答一件事：
`OpenSpec`、`SpecKit`、`SpecFact` 在本项目中的“工具能力边界”到底是什么，以及如何调用，避免把“工具本体”与“仓库命名约定”混为一体。

---

## 2. 定义与边界

1. 工具本体：上游官方或外部分发的 CLI/命令能力。
2. 仓库约定：本仓库内部目录、脚本、门禁规则（repo-local contract）。
3. 适配层：把工具本体接到本仓流程的桥接代码（adapter/wrapper）。
4. 禁止混称：不得把“仓库目录名”直接写成“工具官方能力”。

---

## 3. 能力总览

| 工具 | 本体形态 | 在本项目中的角色 | 非角色（不负责） |
| --- | --- | --- | --- |
| OpenSpec | CLI + 官方工具集成文档 | 规范生命周期语义与结构化操作（init/validate/archive 等） | 不负责本仓任务主控、不负责 DECP 兼容逻辑 |
| SpecKit | CLI（`specify`）+ AI agent slash commands | 规范草案与工作流模板加速 | 不负责控制面真相、不负责替代 OpenSpec 语义 |
| SpecFact | 外部 CLI/适配器（本仓为 optional adapter 模式） | 输出或消费 drift 报告，驱动治理任务同步 | 不负责任务系统主控、不负责文档控制面 |

关键结论：

1. 三者都不是“常驻服务主控”；核心形态是本地可调用命令能力。
2. Docker 只是可选封装载体，不改变能力归属。
3. 本仓 `specs/changes/decisions` 是治理目录约定，不是 OpenSpec 官方目录本体。

---

## 4. 输入输出契约

---
## 4.1 OpenSpec

输入：

1. 仓库路径与规范上下文。
2. OpenSpec 约定目录（官方默认为 `openspec/...`）。

输出：

1. 结构化规范资产（changes/specs/tasks 等）。
2. 校验状态（通过/失败 + 诊断信息）。

本仓适配规则：

1. 允许保留 repo-local 目录（`specs/changes/decisions`），但必须显式声明为“映射层”。
2. 自定义检查脚本仅补仓库特定约束，不得重写完整 OpenSpec 语义。

---
## 4.2 SpecKit

输入：

1. `specify` CLI 参数与模板上下文。
2. AI coding agent 上下文（仅在 `/speckit.*` 场景需要）。

输出：

1. 规范草案、计划或任务模板。
2. 供后续 OpenSpec/仓库门禁继续校验的文档骨架。

依赖边界：

1. `specify` CLI 路径可独立运行（本地/容器均可）。
2. `/speckit.*` 路径依赖 AI coding agent 的模型后端，不等价于纯 CLI。

---
## 4.3 SpecFact

输入：

1. 代码与规范差异信号（或上游 drift 结果）。
2. 本仓约定的 drift 报告路径（如 `var/artifacts/specfact/drift_report.json`）。

输出：

1. drift 发现结果（finding/severity/owner 等）。
2. 同步结果产物（如 `drift_issue_sync.json`），供控制面入库。

本仓现状边界：

1. `specfact` 为 optional adapter，是否强制由环境变量与门禁决定。
2. 主流程消费“报告契约”，而不是把 SpecFact 内部实现细节写进业务脚本。

---

## 5. 调用路径契约（强制）

1. `CLI-first`：默认用官方 CLI 或仓库封装脚本调用工具能力。
2. `MCP-thin-bridge`：MCP 仅做调用桥，不扩展或改写工具语义。
3. `IDE/Slash optional`：slash 命令是交互层增强，不是唯一执行路径。
4. `No wheel reinvention`：禁止在仓库脚本里重造 OpenSpec/SpecKit/SpecFact 的主语义引擎。

---

## 6. 运行环境契约（Host vs Docker）

| 场景 | Host 允许 | Docker 必须 | 说明 |
| --- | --- | --- | --- |
| 日常规范编辑与草案迭代 | 是 | 否 | 开发效率优先 |
| 发布前统一门禁与回归 | 仅豁免模式 | 是 | 保持确定性与可审计性 |
| 控制面同步（YouTrack/GitLab） | 是 | 建议 | 可本地联调，正式流程走门禁链 |
| 漂移治理 apply | dry-run 可本地 | 正式 apply 建议 | 避免错误写入主控 |

---

## 7. 非目标与禁行模式

非目标：

1. 不把 OpenSpec/SpecKit/SpecFact 变成新的任务主控系统。
2. 不让任何 IDE 插件直连任务系统绕过 `ControlPlanePort`。
3. 不在文档中把“目录结构”冒充“官方工具语义”。

禁行模式（发现即修）：

1. 脚本直接写死 provider API，绕过控制面端口。
2. 把 repo-local 目录命名说成 OpenSpec 官方目录。
3. 只支持 `/speckit.*` 不提供 CLI 回退路径。
4. 把 SpecFact 私有字段当成跨系统稳定协议。
5. 为某 IDE 复制一套独立规范引擎。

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
2. IDE 不可用时，主流程仍可通过 CLI 完成。
3. 文档中已明确“官方工具目录/语义”与“仓库目录约定”的边界。
4. 控制面、规范面、漂移面之间通过契约交互，而非硬编码直连。
5. `Mode-S` 与 `Mode-P` 均遵守同一工具能力契约。

---

## 9. 参考来源

官方来源：

1. OpenSpec：https://openspec.dev/
2. OpenSpec 仓库：https://github.com/Fission-AI/OpenSpec
3. OpenSpec Getting Started：https://github.com/Fission-AI/OpenSpec/blob/main/docs/getting-started.md
4. OpenSpec CLI：https://github.com/Fission-AI/OpenSpec/blob/main/docs/cli.md
5. OpenSpec Supported Tools：https://github.com/Fission-AI/OpenSpec/blob/main/docs/supported-tools.md
6. SpecKit 仓库：https://github.com/github/spec-kit
7. SpecKit Installation：https://github.github.com/spec-kit/installation.html
8. SpecKit Quickstart：https://github.github.com/spec-kit/quickstart.html
9. SpecKit Upgrade：https://github.github.com/spec-kit/upgrade.html

仓库事实：

1. `scripts/checks/check_spec_deltas.py`（repo-local 规范补差检查）
2. `scripts/maintenance/sync_specfact_drift_gitlab.py`（SpecFact 报告同步）
3. `tools/agentic/Dockerfile`（工具容器化封装）
4. `tools/agentic/docker-compose.agentic-tools.yml`（工具运行时编排）
5. `.config/tooling/repo/work_tracking.toml`（主控策略）
6. `.config/tooling/repo/execution_boundary.toml`（Docker-first 边界）
