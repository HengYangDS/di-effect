# 02 终局完美设计（本地优先 + 可插拔 + 深度解耦）

最后更新：2026-03-17

## 1. 终局定义（先给结论）

终局不是“换一个工具”，而是“稳定的可插拔系统”：

1. 本地优先：开发、治理、验证、恢复都可在本地完整闭环。
1. 单主控可切换：`As-Is` 默认 `GitLab`，`To-Be` 可切为 `YouTrack(local)`，且不改业务脚本。
1. 能力复用优先：OpenSpec/SpecKit/SpecFact/DocOS 负责各自专长，不再重复造轮子。
1. 运行时治理独立：Docker-first 负责关键执行边界，不与任务主控强绑定。
1. 机会演进独立：发现、评分、同步、修复是通用流水线，不依赖 legacy control-plane 数据结构。
1. 最终零残留：仓库内无 legacy control-plane、legacy task orchestrator、legacy parallel spec runner、legacy goal synthesis adapter 的活跃代码与活跃文档。

---

## 2. 终局架构（六平面）

---

## 2.1 控制面（Control Plane）

目标：把“任务生命周期”从具体平台解耦。

统一端口（示意）：

```text
ControlPlanePort
  - create_work_item()
  - update_work_item()
  - transition_state()
  - add_evidence_link()
  - query_backlog()
```

provider 插件：

1. `youtrack`（目标默认主控，本地部署优先）
1. `gitlab`（当前默认主控，可切换为镜像/协作端）

硬规则：

1. 任一时刻只允许一个 `master_provider`。
1. 非 master provider 只允许 adapter/mirror 行为。
1. 所有写操作走 `ControlPlanePort`，禁止脚本直连具体 API。

默认主控切换规则：

1. 在迁移完成前，沿用仓库现状：`[defaults].provider = "gitlab"` 与 `single_master = "gitlab"`。
1. 达到切换门禁后，才可把默认改为 `youtrack` 并将 `gitlab` 置为 adapter/mirror。
1. 任何“默认主控”调整都必须通过配置发布，不允许在脚本里写死。

---

## 2.2 规范与决策面（Spec Plane）

目标：把“规范内容”与“工具实现”分层。

1. `OpenSpec`：规范语义校验、结构化建模、CLI 自动化。
1. `SpecKit`：规范草案/模板生成加速器。
1. `specs/changes/decisions`：仓库内规范存储契约（本仓治理约定，不等于 OpenSpec 官方目录）。

OpenSpec 官方目录与仓库目录的边界：

1. OpenSpec 官方目录默认在 `openspec/` 下，包含 `openspec/specs/...` 与 `openspec/changes/...`（`proposal.md/design.md/tasks.md` 等）。
1. 本仓当前 `specs/changes/decisions` 是 repo-local contract，可保留，但必须通过 adapter 映射，不得把这套命名称为 OpenSpec 官方目录。
1. “工具能力（OpenSpec CLI）”与“仓库治理目录（repo contract）”必须在文档和脚本中显式分层。

硬规则：

1. “OpenSpec 工具能力”与“仓库目录约定”必须显式分层描述。
1. 目录规范校验优先复用 OpenSpec 能力；仓库自定义校验仅补差，不重复实现整套语义。

调用路径规则（OpenSpec / SpecKit）：

1. `CLI-first`：主自动化路径使用官方 CLI（OpenSpec CLI、SpecKit CLI）。
1. `MCP-thin-bridge`：MCP/IDE 仅做桥接，不重新定义工具语义。
1. `No semantic re-implementation`：仓库脚本只补仓库特定约束，不重写完整上游语义。

SpecKit 模型依赖边界：

1. `specify` CLI（如 `uvx --from git+https://github.com/github/spec-kit.git specify init ...`）用于本地初始化与模板落盘。
1. `/speckit.*` 命令属于 AI coding agent 交互层，依赖该 agent 的模型后端与上下文会话。
1. 因此工程上应拆分为：`CLI bootstrap` + `agent-assisted authoring`，两者不可混写成单一“服务”。

---

## 2.3 漂移治理面（Drift Plane）

目标：把“规范-实现一致性”交给专门工具，减少脚本拼接。

1. `SpecFact` 负责 drift 检测和证据输出。
1. 输出统一进入 `Opportunity Hub`（而不是直接写某个任务板格式）。

---

## 2.4 运行时治理面（Runtime Plane）

目标：保留 Docker-first 的确定性优势，但与任务系统解耦。

1. 关键门禁和发布路径继续 Docker-first。
1. 运行时健康、调度、恢复仍由 `manage_autonomy_*` 系列承担。
1. 控制面切换（YouTrack/GitLab）不影响 Docker 边界规则。

Host 与 Docker 的职责矩阵：

| 面                      | Host-native（允许）            | Docker-first（必须）        | 备注                                 |
| ----------------------- | ------------------------------ | --------------------------- | ------------------------------------ |
| 控制面 API 适配         | provider SDK 配置、连通性校验  | gate 级流水线执行与策略校验 | Host 侧可做开发联调，门禁仍走 Docker |
| OpenSpec/SpecKit 作者流 | CLI 初始化、草案迭代、IDE 触发 | 发布前统一检查链            | 保证开发效率与发布确定性兼顾         |
| 质量门禁与 CI 等价执行  | 仅限显式豁免                   | 默认强制                    | 以 `execution_boundary.toml` 为准    |
| 文档治理（DocOS）       | 本地预览与增量修复             | 批次校验与发布检查          | 防止“本地过、流水线不过”             |
| 机会演进流水线          | 本地探索与 dry-run             | 正式 apply 与证据留档       | 降低误写主控风险                     |

---

## 2.5 文档治理面（Doc Governance Plane）

目标：DocOS 成为单一文档控制面。

1. `run_docos_rollout` / `generate_ssot_views` / `check_doc_*` 构成统一治理链。
1. 文档必须有：权威级别、状态、来源、废弃策略、冲突裁决规则。
1. 删除“平行叙事”文档，保留可执行和可验证的单一口径。

---

## 2.6 自动演进面（Opportunity & Evolution Plane）

目标：机会发现和任务落地从 legacy control-plane 解耦。

统一流水线：

1. `collect`：采集事件、质量、漂移、运行时信号。
1. `score`：统一评分模型。
1. `select`：策略筛选（可追溯）。
1. `sync`：通过 `ControlPlanePort` 写入主控系统。
1. `verify`：执行后回写效果指标。

关键点：

1. 输入不再假定 `var/tools/agents/events.log` 是唯一真相。
1. 输出不再调用 legacy control-plane task API，而是 provider-agnostic 的控制面端口。

---

## 3. 工具能力复用矩阵（避免重复造轮子）

| 能力              | 复用工具                                        | 终局角色   | 说明                                                  |
| ----------------- | ----------------------------------------------- | ---------- | ----------------------------------------------------- |
| 规范建模/验证     | OpenSpec                                        | 主能力     | 负责规范语义与结构，不再由仓库脚本重复实现整套语义    |
| 规范草案生成      | SpecKit                                         | 加速器     | 快速生成规范骨架，最终仍落入 OpenSpec + repo contract |
| 规范-实现漂移检测 | SpecFact                                        | 主能力     | 负责 drift 报告与证据，不再散落在多脚本               |
| 文档结构治理      | DocOS                                           | 主能力     | 统一 registry/contracts/uniqueness/rollout            |
| 工作控制主控      | YouTrack 或 GitLab                              | 可切主能力 | 由策略切换主控，不改上层流程脚本                      |
| 关键执行边界      | Docker-first runtime                            | 主能力     | 保留，且与工作控制面解耦                              |
| 任务编排（旧）    | legacy control-plane / legacy task orchestrator | 下线       | 终局删除残留，避免双体系并存                          |
| 并行执行（旧）    | legacy parallel spec runner                     | 下线       | 用标准工作树+策略调度替代，保留能力不保留品牌残留     |
| 目标合成（旧）    | legacy goal synthesis adapter                   | 下线       | 其功能并入 Opportunity/Planning pipeline              |

---

## 4. 10 席位模型在终局中的定位

YouTrack 免费版 10 席位方案可作为终局默认组织形态：

1. `1` human admin（最终裁决 + 风险豁免）
1. `1` 项目管理 agent（协调其他 agent）
1. `8` 专业 agent（architect/dev/qa/sre/security/doc/data/intelligence）

这个模型与平台无关：角色是业务抽象，不绑定 YouTrack API 细节。
未来切换到 GitLab 主控，只替换 provider 插件和字段映射，不改角色责任模型。

---

## 5. 终局仓库形态（建议）

建议形成明确分层包（示意）：

```text
packages/di-effect-tooling/src/di_effect_tooling/
  control_plane/
    ports.py
    service.py
    providers/
      youtrack.py
      gitlab.py
  spec_plane/
    openspec_adapter.py
    speckit_adapter.py
  drift_plane/
    specfact_adapter.py
  opportunity/
    pipeline.py
    sync.py
    scoring.py
  doc_governance/
    docos_runtime.py
```

策略单一入口：

1. `.config/tooling/repo/control_plane.toml`（主控选择、adapter 策略、字段映射）
1. `.config/tooling/repo/opportunity.toml`（机会评分与同步策略）
1. `.config/tooling/repo/doc_governance.toml`（DocOS 严格度与治理范围）

---

## 6. 终局硬约束（不可谈判）

1. 活跃代码与活跃文档中，`legacy control-plane/legacy task orchestrator/legacy parallel spec runner/legacy goal synthesis adapter` 关键词为 `0`。
1. 主控切换只改配置，不改业务流程脚本。
1. 规范治理以 OpenSpec+SpecKit+SpecFact+DocOS 的组合能力为主，不再重写同类能力。
1. Docker-first 关键边界持续生效。
1. 所有自动演进任务由统一 Opportunity Pipeline 驱动。

---

## 7. “完美设计”不是空想的原因

当前仓库已经具备实现该终局的主要前提资产：

1. 有 provider policy 与 lock check 基础。
1. 有 YouTrack 本地部署、MCP overlay、角色矩阵与 bootstrap 脚本。
1. 有 Docker-first 边界治理与自治运行时。
1. 有 DocOS 批次治理链路。
1. 有机会挖掘与自动优化脚本体系。

缺的是“统一抽象口 + 严格去残留执行”，而不是从零重建。

---

## 8. 参考来源（官方 + 仓库事实）

官方来源：

1. OpenSpec 站点：[openspec.dev](https://openspec.dev/)
1. OpenSpec 仓库：[Fission-AI/OpenSpec](https://github.com/Fission-AI/OpenSpec)
1. OpenSpec Getting Started：[getting-started.md](https://github.com/Fission-AI/OpenSpec/blob/main/docs/getting-started.md)
1. OpenSpec CLI：[cli.md](https://github.com/Fission-AI/OpenSpec/blob/main/docs/cli.md)
1. OpenSpec Supported Tools：[supported-tools.md](https://github.com/Fission-AI/OpenSpec/blob/main/docs/supported-tools.md)
1. SpecKit 仓库：[github/spec-kit](https://github.com/github/spec-kit)
1. SpecKit Installation：[installation.html](https://github.github.com/spec-kit/installation.html)
1. SpecKit Quickstart：[quickstart.html](https://github.github.com/spec-kit/quickstart.html)
1. SpecKit Upgrade：[upgrade.html](https://github.github.com/spec-kit/upgrade.html)

仓库事实来源：

1. `.config/tooling/repo/work_tracking.toml`（当前默认与单主控锁定）
1. `.config/tooling/repo/execution_boundary.toml`（Docker-first 运行边界）
1. `scripts/run/run_agentic_workflow.py`（工作流仍有 legacy-control-plane 中心化历史）
1. `scripts/checks/check_spec_deltas.py`（repo-local 规范校验补差脚本）
