# DocOS Repo-Wide Landing Blueprint (Repo-Wide / Agent-Ready)

- **Status**: Active
- **Last Updated**: 2026-03-27

## 问题定义

### 第一性原理

文档系统的目标不是“把 Markdown 放进一个目录”，而是同时满足五个不可回避的约束：

1. **Truth**：哪些内容是权威事实，哪些只是派生说明。
1. **Findability**：人和 Agent 都必须能快速定位正确文档。
1. **Changeability**：代码和流程变化后，文档必须能被系统性追踪与更新。
1. **Locality**：某些文档必须与其消费者共址，不能为了“整齐”而强制搬走。
1. **Machine Actionability**：Agent、CI、脚本必须能把文档当作可扫描、可分类、可验证的资产。

如果缺少其中任何一个约束，文档就会腐化：要么真假混杂，要么找不到，要么更新成本高，要么把 Agent 路径搞断。

### “完整覆盖” 的定义

本方案中的“完整覆盖”不是只覆盖 [`docs/`](../../README.md)，而是覆盖 **仓库中全部文档性资产**（排除 `var/` 产出物）：

- 人类阅读型文档：`.md`、`.rst`、部分 `.txt`
- 机器指令型文档：`.yaml`、`.yml`、`.toml`、`.json` 中承担规范/配置/协议说明职责的文件
- 共址说明文件：`README.md`、模板、运行手册、skill 定义、MCP 配置、OpenSpec proposal/spec
- 归档与历史文档：ADR/DEC archive、OpenSpec archive、planning archive
- 门户与索引元数据：registry、taxonomy、contracts、stable paths、redirects、catalog

`var/` 明确排除，因为它是运行产物与证据区，不是设计输入，也不是长期知识载体。

### 当前设计的根本缺陷

本蓝图的方向是对的，但仍然有三个本质缺口：

1. **它是以 [`docs/`](../../README.md) 为边界的 docs-only 设计，不是 repo-wide 设计**。
1. **它把 Agent 当作附属读者，而不是一等消费者**。
1. **它试图用单一物理目录解决全部问题，忽略了“共址文档”的必要性**。

因此，完美的 DocOS 不应等价于“把所有文档都搬进 [`docs/`](../../README.md)”，而应等价于：

> 用统一控制面治理分布在整个仓库中的文档资产，并通过统一门户、统一目录、统一契约、统一索引向人和 Agent 暴露一个逻辑上完整、物理上允许分布的文档系统。

### 与正式项目文档的关系

本文件是**本仓库的落地蓝图**，用于描述该机制如何迁移进入当前仓库。

更一般、可跨项目复用的机制定义见：

- [`docs/guides/reference/documentation-operating-model.md`](../../guides/reference/documentation-operating-model.md)
- [`docs/guides/reference/documentation-system-adoption.md`](../../guides/reference/documentation-system-adoption.md)

两者关系如下：

1. [documentation-operating-model.md](../../guides/reference/documentation-operating-model.md)：抽象机制、工具边界、可复用控制面。
1. [documentation-system-adoption.md](../../guides/reference/documentation-system-adoption.md)：本仓库的正式采用契约与沉淀边界。
1. 本文件：本仓库如何按该机制完成结构重组与迁移。

______________________________________________________________________

## 文档资产全景（排除 `var/`）

### 资产分区原则

每个文档资产必须同时回答三个问题：

1. **它服务谁**：human / agent / both
1. **它属于哪类知识**：canonical / co-located / machine / generated / archive
1. **它的权威等级**：source-of-truth / derived / historical

### 物理资产分区

| 物理分区                                                                                                                                    | 典型内容                                           | 为什么必须保留在原位                              | DocOS 中的角色            |
| ------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------- | ------------------------------------------------- | ------------------------- |
| [`docs/`](../../README.md)                                                                                                                  | SSOT、planning、research、blueprint、portal        | 面向人类阅读与集中呈现                            | **Canonical hub**         |
| [`rules/`](../../../rules/README.md)                                                                                                        | Agent 入口、执行协议、工程准则                     | Agent 必须稳定直达，且与仓库根语义强绑定          | **Operational authority** |
| [`skills/`](../../../skills/README.md)                                                                                                      | `SKILL.md`、`references/`、`agents/interface.yaml` | skill 包是可分发能力单元，说明必须与 skill 共址   | **Capability docs**       |
| [`openspec/specs/`](../../../openspec/specs/README.md) + [`openspec/changes/`](../../../openspec/changes/README.md)                         | `specs/`、`changes/`、archive                      | OpenSpec 本身就是规范资产，不应被 portal 重组破坏 | **Spec/change corpus**    |
| [`tools/`](../../../tools/README.md)                                                                                                        | 各工具 README、接入说明                            | 工具文档与工具资产共址最合理                      | **Tool-local docs**       |
| [`packages/`](../../../packages/)                                                                                                           | 每个 package README 与设计说明                     | 包级文档要紧贴代码边界                            | **Package docs**          |
| [`examples/`](../../../examples/README.md)                                                                                                  | 示例说明、实验说明                                 | 示例与代码样例必须同域维护                        | **Example docs**          |
| [README](../../../README.md) / [`.github/`](../../../.github/) / [`.gitlab/`](../../../.gitlab/) / [`.config/`](../../../.config/README.md) | README、PR/MR 模板、policy 配置说明                | 它们直接驱动协作流程和自动化                      | **Governance surface**    |

### 关键结论

1. **逻辑集中** 不等于 **物理集中**。
1. [`docs/`](../../README.md) 应该是统一门户和规范中心，但不是所有文档的唯一存放地。
1. 非 [`docs/`](../../README.md) 文档必须通过 registry 和 portal 被“逻辑纳管”，而不是被“强制搬家”。
1. 任何会破坏 Agent 直达路径的重组，都不是正确设计。

______________________________________________________________________

## 理论与框架栈

### Diátaxis：解决“文档按什么需求组织”

[Diátaxis](https://diataxis.fr/) 仍然是本方案的基础，因为它解决的是**用户意图分类**问题，而不是物理文件布局问题。

四种类型保持不变：

- `tutorial`：学习导向
- `how-to`：任务导向
- `reference`：事实导向
- `explanation`：理解导向

但 Diátaxis 只解决了一半问题。本项目还需要另外三层现代化框架能力。

### Content Catalog：解决“仓库分布式文档如何统一治理”

DocOS 需要借鉴 **Backstage TechDocs / 内容目录（content catalog）** 的思路：

- 文档可以分布在多个物理区域
- 但所有文档都必须进入统一 catalog
- catalog 决定门户导航、所有权、生命周期、验证规则、搜索权重

换言之，**catalog 是控制面，目录树只是存储面**。

### Docs-as-Code：解决“变更如何进入 CI 门禁”

需要保留现有 `Sphinx + MyST + checks + pytest + OpenSpec` 的 docs-as-code 优势：

- 文档跟代码一起变更
- 文档在 CI 中被校验
- 文档状态可追踪、可 review、可归档

### Stable Paths：解决“Agent 和自动化不能被重构打断”

这是现有设计中最欠缺的一层，也是本项目必须新增的第一原则：

- 对人类可以用 redirect
- 对 Agent 不够，**Agent 依赖真实文件路径**
- 因此必须定义稳定入口路径集合，禁止随意移动

稳定路径优先级高于目录整洁性。

### 渲染框架选型

**推荐：继续使用 `Sphinx + MyST` 作为渲染层，不切换框架；同时引入 catalog 思想。**

理由：

1. 项目已有 Sphinx，切换到 Docusaurus/Antora 的收益不足以覆盖迁移成本。
1. Sphinx 对 API autodoc、交叉引用、构建门禁最成熟。
1. 真正缺的不是新的站点框架，而是 repo-wide catalog、stable paths、sidecar metadata、agent manifest。

未来如果需要多版本、多站点、多仓库聚合，可以在 catalog 层借鉴 Antora 组件模型，但当前不需要为了“现代化”而替换渲染引擎。

### 包级复用优先于脚本堆积

为了让 DocOS 能力可跨项目复用，仓库必须坚持以下实现边界：

1. **可复用控制面逻辑先进入 package**，再由脚本调用。
1. **脚本只做 orchestration**，不承载唯一业务语义。
1. **第三方成熟能力优先**，package 只做 glue layer，而不是重写 lint/schema/render/catalog 平台。

在本仓库中，这意味着：

- `di_effect_tooling.docs.*` 承载可复用 DocOS 路径、控制面、rollout planning 等能力；
- [`scripts/run/run_docos_rollout.py`](../../../scripts/run/run_docos_rollout.py) 一类入口只负责
  repo-local 批次编排；
- 未来其他仓库应优先复用 package 模块，而不是复制脚本。

______________________________________________________________________

## 用户模型：人类与 Agent 并列

### 四类一等用户

1. **使用者**：集成和使用 `di-effect` 的开发者
1. **贡献者**：修改代码、文档、测试的工程成员
1. **运维者**：维护 CI/CD、控制面、运行时环境的人
1. **AI Agent**：执行阅读、修改、验证、协调任务的自动化主体

### Agent 不是“特殊说明页”，而是系统消费者

Agent 需要的不是“更多散文”，而是：

- 稳定入口
- 机器可解析目录
- 权威顺序
- 文档与代码的影响映射
- 对 YAML/TOML/JSON 类 machine docs 的一致分类

因此，DocOS 必须同时提供：

- **Human Portal**：给人浏览
- **Agent Manifest**：给 Agent/脚本消费
- **Stable Path Contract**：给自动化保底

### Agent 友好约束

1. [`rules/agents/agents.md`](../../../rules/agents/agents.md)、[`rules/guidelines.md`](../../../rules/guidelines.md)、关键 SSOT/Runbook 路径必须进入稳定路径名单。
1. 任何 redirect 不能替代 Agent 真实入口；需要真实文件仍然存在，或提供真实兼容 shim。
1. 非 Markdown 的 machine docs 必须有 sidecar 或 registry 元数据，不能成为盲区。
1. 门户导航、registry、checks 必须能覆盖 [`docs/`](../../README.md) 外的文档。

______________________________________________________________________

## Repo-Wide DocOS 架构

### 三层架构

```text
Experience Plane（体验层）
  - Sphinx Portal
  - 搜索、导航、landing pages、cross-links
  - 面向 human first，但可导出 machine index

Control Plane（控制层）
  - registry.toml
  - taxonomy.toml
  - contracts.toml
  - stable_paths.toml
  - redirects.toml
  - collections.toml
  - catalog.json（生成）
  - checks / reports / freshness / impact analysis

Storage Plane（存储层）
  - docs/
  - rules/
  - skills/
  - openspec/
  - tools/
  - packages/
  - examples/
  - root templates / config docs
```

为避免 `tooling` 再次变成大杂烩，本仓库落地时还必须增加一个 **package implementation layer**：

```text
Reusable Package Layer（可复用实现层）
  - di_effect_tooling.docs.paths
  - di_effect_tooling.docs.control_plane
  - di_effect_tooling.docs.rollout
  - future: catalog / contracts / integration slices
```

边界要求：

- package 层负责复用抽象；
- script 层负责批次执行与 operator UX；
- 文档层负责规范和采用契约；
- 不允许把全部逻辑继续堆回 [`scripts/`](../../../scripts/README.md) 或无边界堆进 `tooling`。

### 仓库控制面与运行面的关系

除了 DocOS 三层架构，本仓库还存在两个必须显式接入的邻接平面：

| 平面                        | 当前仓库中的角色                         | 与 DocOS 的接口                                                         |
| --------------------------- | ---------------------------------------- | ----------------------------------------------------------------------- |
| work-tracking control plane | YouTrack 单主控，GitLab 协作/镜像/交付面 | 负责任务状态、责任归属、review/cutover 流程；DocOS 只记录契约与可发现性 |
| run plane                   | Docker-first 运行、worker、CI、验证脚本  | 负责可执行证明；DocOS 只登记入口、规则、证据位置                        |

因此完整闭环应当是：

1. **OpenSpec** 定义 change intent / delta / design / tasks；
1. **DocOS** 定义知识资产分类、稳定路径、目录、治理门禁；
1. **YouTrack/GitLab** 定义交付推进、状态与协作边界；
1. **Docker/CI/runtime** 定义运行验证与执行证据。

这四者必须串联，但不能互相吞并。

### 逻辑域（Logical Domains）

逻辑域用于导航与治理，不要求与物理路径一一对应。

| logical domain | 主要内容                                                | 典型物理来源                                                                                                                                     |
| -------------- | ------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| `onboarding`   | 新人入门、安装、快速开始、贡献                          | [`docs/`](../../README.md), 根 [README](../../../README.md)                                                                                      |
| `architecture` | 核心架构、DSL、类型系统、生命周期                       | [`docs/architecture/`](../../architecture/)                                                                                                      |
| `guides`       | 使用/运维/how-to                                        | [`docs/guides/`](../../guides/), [`tools/`](../../../tools/README.md)                                                                            |
| `reference`    | 术语、命令、API、runbook 索引                           | [`docs/`](../../README.md), [`packages/`](../../../packages/), [`tools/`](../../../tools/README.md)                                              |
| `decisions`    | ADR、DEC                                                | [`docs/adr/`](../../adr/README.md), [`docs/dec/`](../../dec/README.md)                                                                           |
| `planning`     | roadmap、program、迁移计划                              | [`docs/planning/`](../../planning/README.md)                                                                                                     |
| `operations`   | CI、control plane、runtime、蓝图                        | [`docs/`](../../README.md), [`docs/operations/blueprint/`](./README.md)                                                                          |
| `research`     | 外部研究与评估                                          | [`docs/studies/`](../../studies/)                                                                                                                |
| `agentic`      | Agent 协议、MCP、协同、workspace                        | [`rules/`](../../../rules/README.md), [`tools/mcp/`](../../../tools/mcp/README.md), [`docs/`](../../README.md)                                   |
| `governance`   | 规范、模板、policy、贡献边界                            | [`rules/`](../../../rules/README.md), [`.github/`](../../../.github/), [`.gitlab/`](../../../.gitlab/), [`.config/`](../../../.config/README.md) |
| `packages`     | 包级 README 与 API surface 说明                         | [`packages/`](../../../packages/) 下的 `*/README.md`                                                                                             |
| `examples`     | 示例导览、实验说明                                      | [`examples/`](../../../examples/README.md)                                                                                                       |
| `specs`        | OpenSpec capability-local specs、proposal、archive 索引 | [`openspec/`](../../../openspec/)                                                                                                                |

### 文档类型（Knowledge Classes）

除 Diátaxis 外，每个资产还要标记其知识类别：

| knowledge class | 含义                    | 典型例子                                                                                                                                                                                                                     |
| --------------- | ----------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `canonical`     | 项目级权威说明          | `docs/**`、核心架构文档                                                                                                                                                                                                      |
| `co_located`    | 必须贴近消费者的说明    | [`rules/`](../../../rules/README.md), [`skills/`](../../../skills/README.md), [`packages/`](../../../packages/) 下的 `*/README.md`                                                                                           |
| `machine`       | 机器直接消费的规范/配置 | [Skills Index](../../../skills/README.md) 中各 skill 的 [`interface.yaml`](../../../skills/di-effect-ssot-doc-governance/agents/interface.yaml)；[`assembly.toml`](../../../.config/tooling/mcp/assembly.toml) 等 MCP config |
| `generated`     | 自动生成、不可手工编辑  | API docs、catalog.json                                                                                                                                                                                                       |
| `historical`    | 归档、审计、历史资料    | OpenSpec archive、ADR archive                                                                                                                                                                                                |

### “三重身份”模型

每个文档资产在 DocOS 中必须有三重身份：

1. **物理身份**：真实路径在哪里。
1. **逻辑身份**：属于哪个 domain / 哪种 doc type / 哪种 knowledge class。
1. **治理身份**：权威级别、生命周期、owner、验证规则、稳定路径要求是什么。

这三重身份缺一不可。只有这样，DocOS 才能同时支持物理分布和逻辑统一。

______________________________________________________________________

## 控制面设计

### Registry：单一文档目录

[`docs/_meta/registry.toml`](../../_meta/registry.toml) 不再只记录 [`docs/`](../../README.md)，而记录**整个仓库的文档资产**。

建议字段：

```toml
[[doc]]
id = "rules-agents-entrypoint"
path = "rules/agents/agents.md"
zone = "rules"
format = "md"
logical_domain = "agentic"
doc_type = "reference"
knowledge_class = "co_located"
audience = "agent"
authority = "source_of_truth"
status = "active"
owner = "architecture-committee"
portal = true
stable_path = true
render = true
last_updated = "2026-03-22"
```

关键点：

- `path` 是真实 repo 路径，不允许只登记虚拟路径。
- `portal=true` 表示进入站点导航，不等于文件必须位于 [`docs/`](../../README.md)。
- `stable_path=true` 表示路径重构受严格约束。
- `render=false` 可用于 machine docs 或仅索引不渲染的配置文件。

### Metadata：frontmatter 与 sidecar 并存

不是所有文档都适合内嵌 frontmatter。

| 资产类型                                          | 元数据方式                                      |
| ------------------------------------------------- | ----------------------------------------------- |
| `.md` / `.rst` 人类文档                           | frontmatter 或标准头部                          |
| `.yaml` / `.yml` / `.toml` / `.json` machine docs | sidecar：`<file>.docmeta.toml` 或 registry-only |
| generated 文档                                    | 生成器写入 registry + provenance                |
| archive 文档                                      | registry 最小字段 + historical 标记             |

### Control Objects

除现有 [`registry.toml`](../../_meta/registry.toml)、[`contracts.toml`](../../_meta/contracts.toml)、
[`taxonomy.toml`](../../_meta/taxonomy.toml)、[`redirects.toml`](../../_meta/redirects.toml) 外，
补齐以下控制对象：

- [`stable_paths.toml`](../../_meta/stable_paths.toml)：声明 Agent/CI/外部引用不可轻易变更的路径
- [`collections.toml`](../../_meta/collections.toml)：定义 portal collections 与导航分组
- [`catalog.json`](../../_meta/catalog.json)：由 CI 生成，供搜索、Agent、脚本消费
- [`ownership.toml`](../../_meta/ownership.toml)：将文档域映射到 owner / review cadence
- `provenance.toml`：generated 文档与其源文件映射

### Stable Paths Contract

稳定路径契约至少覆盖以下资产：

- [`rules/agents/agents.md`](../../../rules/agents/agents.md)
- [`rules/agents/autonomy.md`](../../../rules/agents/autonomy.md)
- [`rules/agents/coordination.md`](../../../rules/agents/coordination.md)
- [`rules/guidelines.md`](../../../rules/guidelines.md)
- [`docs/README.md`](../../README.md)（若未来迁移，必须保留兼容入口）
- 关键 [runbook registry](../../guides/reference/runbook-registry.md)、[repo layout](../../guides/reference/repo-layout.md)、[autonomous execution](../../guides/reference/autonomous-execution.md) 文档
- [OpenSpec Specs](../../../openspec/specs/README.md) 中各 capability 的 `spec.md`（对应 `openspec/specs/*/spec.md`）
- [`openspec/changes/template.md`](../../../openspec/changes/template.md)
- [Skills Index](../../../skills/README.md) 中各 skill 的 [`interface.yaml`](../../../skills/di-effect-ssot-doc-governance/agents/interface.yaml)（对应 `skills/*/agents/interface.yaml`）

原则：

1. 稳定路径默认不能直接删除或改名。
1. 如必须迁移，先新增兼容层，再迁移消费者，再删除旧路径。
1. 对 Agent 入口文档，redirect 不构成兼容；必须保留真实文件可读取。

______________________________________________________________________

## 契约与生命周期

### 契约分级（按资产类别，不只按目录）

| 级别            | 适用对象                                                        | 最低要求                                                          | 违规后果          |
| --------------- | --------------------------------------------------------------- | ----------------------------------------------------------------- | ----------------- |
| `L1-strict`     | 核心 canonical docs、ADR/DEC、Agent entrypoints、OpenSpec specs | 完整元数据、owner、review_after、stable path、anchors、uniqueness | 阻断合并          |
| `L2-standard`   | guides、operations、package/tool READMEs、portal docs           | 元数据、registry、naming、freshness                               | 阻断合并          |
| `L3-light`      | research、examples、辅助说明                                    | 标题、last_updated、registry                                      | 警告 + 自动 issue |
| `L4-machine`    | YAML/TOML/JSON machine docs                                     | registry/sidecar、schema 校验、consumer 声明                      | 阻断合并          |
| `L5-historical` | archive、历史 planning、superseded docs                         | historical 标记、来源、不可编辑策略                               | 只允许受控更新    |

### 生命周期

```text
draft -> active -> stale -> archived
          |         |
          |         └-> superseded
          └-> deprecated
```

- `draft`：新建中，未进入正式引用
- `active`：当前有效
- `stale`：过 review_after 未更新
- `deprecated`：仍可读，但已有替代入口
- `superseded`：被新规范替代
- `archived`：只读历史

### Archive 原则

archive 不是垃圾桶，而是受控历史层：

- 必须保留 provenance
- 必须说明为何归档
- 不能继续充当权威入口
- portal 默认弱化展示，但 catalog 必须仍可检索

______________________________________________________________________

## 自动化与门禁

### Repo-Wide Checks

现有 `check_doc_*` 需要从 [`docs/`](../../README.md) 扩展为 **repo-wide doc governance**：

- [`check_doc_registry.py`](../../../scripts/checks/check_doc_registry.py)：所有受管资产都必须进入 registry
- [`check_doc_contracts.py`](../../../scripts/checks/check_doc_contracts.py)：按 L1-L5 校验字段和状态
- [`check_doc_naming.py`](../../../scripts/checks/check_doc_naming.py)：不同 zone 采用不同命名规则，但统一由 taxonomy 驱动
- [`check_doc_freshness.py`](../../../scripts/checks/check_doc_freshness.py)：按 owner/review cadence 追踪 stale
- [`check_doc_anchors.py`](../../../scripts/checks/check_doc_anchors.py)：对 render=true 的文档校验链接
- [`check_doc_size.py`](../../../scripts/checks/check_doc_size.py)：只对 human docs 做大小约束，不对 machine docs 生硬套用

### 新增检查

- `check_doc_stable_paths`：禁止破坏稳定路径契约
- [`check_doc_sidecars.py`](../../../scripts/checks/check_doc_sidecars.py)：machine docs 缺 sidecar / registry 元数据时报错
- `check_doc_catalog_sync`：portal navigation 与 registry 不一致时报错
- `check_doc_zone_rules`：例如 [`rules/`](../../../rules/README.md)、[`skills/`](../../../skills/README.md)、[`openspec/`](../../../openspec/) 的专属契约
- `check_doc_renderability`：渲染型文档必须能被 Sphinx/MyST 正常纳入
- [`check_machine_doc_schema.py`](../../../scripts/checks/check_machine_doc_schema.py)：对 skill YAML、[`assembly.toml`](../../../.config/tooling/mcp/assembly.toml) 等 MCP config、以及代表性 [`doc_naming.toml`](../../../.config/tooling/repo/doc_naming.toml) 这类 policy TOML 做 schema 校验

### 生成产物

CI 额外生成：

- [`docs/_meta/catalog.json`](../../_meta/catalog.json)
- [`docs/_meta/health-report.md`](../../_meta/health-report.md)
- `docs/_meta/stale_report.md`（按需由
  [`scripts/docs/generate_stale_report.py`](../../../scripts/docs/generate_stale_report.py) 生成）
- [`docs/_meta/agent_manifest.json`](../../_meta/agent_manifest.json)

其中 [`agent_manifest.json`](../../_meta/agent_manifest.json) 用于给 Agent 提供最小稳定入口集合、
权威顺序、关键文档索引和 machine docs 映射。

______________________________________________________________________

## OpenSpec、Rules、Skills 与 DocOS 的关系

### OpenSpec

OpenSpec 管理的是**变更语义与规格演进**，不是整个文档系统。

- [`openspec/specs/`](../../../openspec/specs/README.md)：系统应然行为
- [`openspec/changes/`](../../../openspec/changes/README.md)：变更提案与 delta specs
- [`openspec/changes/archive/`](../../../openspec/changes/archive/README.md)：历史变更证据

DocOS 不替代 OpenSpec；DocOS 只负责：

- 把 OpenSpec 资产纳入统一 catalog
- 在门户中提供索引与跳转
- 在 CI 中校验这些规范资产的元数据、稳定路径、归档策略

### Rules

[`rules/`](../../../rules/README.md) 是**操作性权威面**，不是“零散文档区”。

它必须被视为 DocOS 的一级受管分区，因为这里定义了：

- Agent 入口
- 工程指导
- 自主权与协调协议
- lint baselines 与规则集合

### Skills

[`skills/`](../../../skills/README.md) 是**能力包文档面**：

- `SKILL.md` 是人类与 Agent 的能力说明
- `references/` 是背景材料
- `agents/interface.yaml` 是 machine doc

因此 skills 必须进入同一 catalog，但物理上继续保持共址，不搬入 [`docs/`](../../README.md)。

______________________________________________________________________

## 完整工作流

```text
需求 / 变更意图
  -> OpenSpec change proposal
  -> impact analyzer 找到受影响代码 + 文档资产
  -> 作者更新代码 / tests / docs / machine docs
  -> repo-wide checks 校验 registry / contracts / stable paths / schema / anchors
  -> Sphinx portal 重建 + [`catalog.json`](../../_meta/catalog.json) 重建
  -> merge
  -> stale / archive / quarterly health report 持续治理
```

关键新增点：

1. **impact analyzer** 必须能识别 [`docs/`](../../README.md) 外文档受影响面。
1. OpenSpec change 可以声明 `affected_doc_ids`，但最终以 catalog 实际扫描结果为准。
1. Agent 执行时优先读取 [`agent_manifest.json`](../../_meta/agent_manifest.json)
   与稳定入口路径，而不是猜测目录结构。

______________________________________________________________________

## 迁移路线图

### Phase 0 — 冻结入口与建模 ✅

- [x] 盘点全部受管文档资产（[`docs/`](../../README.md) + 非 [`docs/`](../../README.md)）
- [x] 定义 registry schema（当前 519 documents，v1 schema）
- [x] 创建 [`stable_paths.toml`](../../_meta/stable_paths.toml)（12 条，覆盖 Agent 入口 +
  控制面 + OpenSpec）
- [x] 创建 [`collections.toml`](../../_meta/collections.toml)（8 collections）
- [x] 创建 [`ownership.toml`](../../_meta/ownership.toml)（8 zone owners）
- [x] 生成 [`catalog.json`](../../_meta/catalog.json)（已修复：之前因 registry key 不匹配导致
  entries 为空）
- [x] 冻结 Agent 稳定入口清单（已修复：目录型路径的存在性检测）

### Phase 1 — 先纳管，后重组 ✅

- [x] 让现有 `check_doc_*` 支持 repo-wide 扫描（`quality_root` 已切到 `.`）
- [x] 将 [`rules/`](../../../rules/README.md)、[`skills/`](../../../skills/README.md)、
  [`openspec/`](../../../openspec/)、[`tools/`](../../../tools/README.md)、以及
  [`packages/`](../../../packages/) 下的 package README 面纳入 registry
- [x] 添加 `repo-co-located` 契约覆盖非 [`docs/`](../../README.md) 分区
- [x] 为 machine docs 建 registry-only 元数据（61 machine docs 注册，含 v2 字段）
- [x] 生成 [`agent_manifest.json`](../../_meta/agent_manifest.json)（已修复：registry key +
  目录路径检测）
- [x] 在不改物理路径的前提下先打通 portal 索引
- [x] registry 升级到 v2 schema（580 条全部含 knowledge_class/authority/render/portal）
- [x] 新增 `check_doc_registry_v2` 检查器校验 v2 字段完整性
- [x] 清理 near-duplicate 误报（CHANGELOG.md + tasks.md skip）和 H1 缺失

### Phase 2 — 门户虚拟化 ✅（部分）

- [x] 让 portal 按 logical domain 展示全部资产（catalog-driven README 已重写）
- [ ] 生成 rules / skills / openspec / packages / examples 的 landing/index 页面
- [ ] 建立跨 zone 搜索与 breadcrumbs
- [ ] 为稳定路径建立“真实文件 + 门户索引”双轨模式

### Phase 3 — 内容重构 ✅

- [x] 合并 [`docs/architecture/`](../../architecture/) 碎片（ssot/core 85→7）
- [x] 合并 [`docs/guides/`](../../guides/) 碎片（ssot/guides 469→70）
- [x] 顶层 stub 文件归位或删除
- [x] blueprint / planning / research 重新分类
- [x] 仅在不破坏 stable paths 的前提下调整物理路径

### Phase 4 — 机器文档治理 ✅

- [x] 为 skill YAML、关键 policy TOML 建 JSON Schema（`resources/schema/docos/`）
- [x] 实现 `check_machine_doc_schema`（59 docs validated）
- [x] 让 catalog 能区分 human docs（519）和 machine docs（61）
- [x] 修复 8 个 policy TOML 缺 `[meta]` section 的合规缺陷
- [x] 为全部 61 个 machine docs 创建 `.meta.toml` sidecar（owner/description/doc_type/schema_ref）
- [x] 实现 `check_doc_sidecars` 检查器（61 sidecars validated）

### Phase 5 — 固化与运营 ✅

- [x] 季度文档健康报告
  ([`generate_health_report.py`](../../../scripts/docs/generate_health_report.py) →
  [`docs/_meta/health-report.md`](../../_meta/health-report.md))
- [x] [`check_stable_path_integrity.py`](../../../scripts/checks/check_stable_path_integrity.py)
  检查器（CI 门禁：stable paths 不可无感删除）
- [x] [`generate_stale_report.py`](../../../scripts/docs/generate_stale_report.py)：
  基于 ownership 审查周期自动检测过期文档
- [x] [`generate_deprecated_proposals.py`](../../../scripts/docs/generate_deprecated_proposals.py)：
  检测 `status: deprecated` 超 90 天的文档并生成归档建议
- [x] [`generate_toctree.py`](../../../scripts/docs/generate_toctree.py)：从 `catalog.json`
  按 zone 自动生成 RST toctree 导航
- [x] [`check_doc_impact.py`](../../../scripts/docs/check_doc_impact.py)：当 OpenSpec change
  声明 `affected_doc_ids` 时自动校验文档是否已更新
- [x] 用健康指标约束文档腐化回潮（stale report + deprecated proposals + health report 三报告联动）

______________________________________________________________________

## 量化目标

| 指标                                  | 初始基线                     | 当前状态（Phase 5 后）                           | 终态         |
| ------------------------------------- | ---------------------------- | ------------------------------------------------ | ------------ |
| 受管文档覆盖范围                      | 仅 `docs/ssot` 为主          | ✅ registry 581 条（520 human + 61 machine）     | 全量受管     |
| [`docs/`](../../README.md) 盲区       | 存在                         | ✅ 0（contracts 全覆盖）                         | 0            |
| [`docs/`](../../README.md) 外文档盲区 | 大量存在                     | ✅ 0（`repo-co-located` 契约覆盖）               | 0            |
| Agent 稳定入口契约                    | 无                           | ✅ 20 条 stable paths（含 audience/freeze v2）   | 制度化       |
| catalog.json 完整性                   | entries 为空（bug）          | ✅ 581 entries，100% exists，全部含 v2 字段      | catalog 驱动 |
| agent_manifest 完整性                 | 目录路径 exists=false（bug） | ✅ 20 stable paths + 61 machine docs             | 完整         |
| machine docs 治理                     | 基本无                       | ✅ 61 条注册 + schema 校验 + 61 sidecar          | 完整纳入     |
| 稳定路径保护                          | 无                           | ✅ `check_stable_path_integrity` CI 门禁         | 制度化       |
| registry schema 版本                  | v1（缺 zone/render 等字段）  | ✅ v2（knowledge_class/authority/render/portal） | v2           |
| 存量文档质量                          | 部分缺 H1、层级过深          | ✅ uniqueness + contracts 全部 passed            | 长期维持     |
| 健康报告                              | 无                           | ✅ health + stale + deprecated 三报告联动        | 季度自动     |
| 文档影响分析                          | 无                           | ✅ `check_doc_impact.py` affected_doc_ids 校验   | 变更流程纳入 |
| Portal 导航自动化                     | 手工 toctree                 | ✅ `generate_toctree.py` catalog-driven 自动生成 | 一键重建     |

______________________________________________________________________

## 已修复问题记录（2026-03-24）

本次修订修复了以下阻碍 DocOS 控制面正常工作的 bug：

1. **catalog.py registry key 不匹配**：代码读取 `registry["entries"]`，但真实 `registry.toml` 使用 `[[documents]]` key，导致 `catalog.json` 的 `entries` 始终为空数组。已修复为优先读 `documents`，向后兼容 `entries`。
1. **manifest.py registry key 不匹配**：同上问题导致 `machine_docs` 始终为空。已同步修复。
1. **manifest.py 目录路径存在性检测**：`stable_paths.toml` 中 [`openspec/specs`](../../../openspec/specs/README.md) 和 [`openspec/changes`](../../../openspec/changes/README.md) 是目录，但代码用 `is_file()` 检测，导致 `exists: false`。已修复为 `is_file() or is_dir()`。
1. **zone 字段兼容**：registry v1 使用 `domain` 字段而非 `zone`，catalog/manifest 生成器已添加 fallback。
1. **测试 fixtures 与真实数据不一致**：测试用 `[[entries]]` 掩盖了代码错误，已更新为 `[[documents]]` 并新增 legacy `[[entries]]` 向后兼容测试。

______________________________________________________________________

## 最终结论

完美的 DocOS 不是“一个更漂亮的 [`docs/`](../../README.md) 目录”，而是一个 **repo-wide、agent-ready、catalog-driven、stable-path-aware** 的文档操作系统。

它必须同时做到：

1. **对人类清晰**：用 Diátaxis + 逻辑域组织知识。
1. **对 Agent 稳定**：用 stable paths + agent manifest 提供确定入口。
1. **对自动化可治理**：用 registry、contracts、schema、catalog 做控制面。
1. **对仓库现实友好**：允许文档分布在 [`docs/`](../../README.md)、
   [`rules/`](../../../rules/README.md)、[`skills/`](../../../skills/README.md)、
   [`openspec/`](../../../openspec/)、[`tools/`](../../../tools/README.md)、
   [`packages/`](../../../packages/)、[`examples/`](../../../examples/README.md) 等真实消费位置。
1. **对未来可演进**：先纳管、后重构；先保证路径与治理，再做内容压缩与结构优化。

如果遵守这五点，文档不会再退化成“只在 [`docs/`](../../README.md) 内部看起来整齐、但对 Agent 和 repo 实际结构不友好”的假秩序，而会成为一个真正可持续的知识系统。
