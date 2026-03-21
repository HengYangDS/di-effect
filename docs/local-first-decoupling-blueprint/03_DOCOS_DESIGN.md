# DocOS 完整设计方案

Status: proposed
Last Updated: 2026-03-22
Owner: architecture-committee

---

## 1. 第一性原理：文档为什么会腐化

### 1.1 文档的本质

文档是**知识的快照**。与代码不同，代码有编译器和测试作为真值守护，文档没有天然的"编译器"——
没有什么东西会在文档过时时报错。这是文档腐化的根本原因。

从第一性原理出发，文档治理必须回答三个问题：

1. **写什么**（内容边界）——每篇文档服务于哪种用户需求？
1. **放哪里**（组织结构）——用户如何找到它？作者如何知道放在哪？
1. **何时淘汰**（生命周期）——谁负责维护？过时了怎么办？

如果这三个问题中任何一个没有强制机制，文档就会退化为"只增不减的垃圾场"。

### 1.2 当前腐化诊断

| 根因                    | 表现                                                  | 量化                                |
| ----------------------- | ----------------------------------------------------- | ----------------------------------- |
| **无内容分类标准**      | ssot/core 同时存放架构 spec、快速入门、FAQ、术语表    | 85 个文件混杂 6 种文档类型          |
| **碎片化失控**          | 一个概念被拆成多个 \<50 行文件，每个文件 40% 是元数据 | 62% 文件 \<50 行，元数据开销 35-52% |
| **嵌套过深**            | data-platform 6-8 层嵌套，用户无法导航                | 最大嵌套 8 层                       |
| **无淘汰机制**          | research 250 文件无 freshness 标注，只增不减          | 250 文件完全失控                    |
| **治理边界 ≠ 文档边界** | check 脚本只扫 ssot/，其余 300 文件无人管             | 30% 完全盲区                        |
| **顶层散落**            | 7 个 portal stub（10-22 行）+ 6 个实质文件混在一起    | 15 个文件无归属                     |

---

## 2. 理论基础：Diátaxis 框架

### 2.1 为什么选 Diátaxis

[Diátaxis](https://diataxis.fr/) 是当前最成熟的文档组织理论框架，被 Django、Cloudflare、
Gatsby、NumPy 等数百个项目采用。它基于对**工艺（craft）的两个维度**的严格分析：

- **action vs. cognition**（实践知识 vs. 理论知识）
- **acquisition vs. application**（学习阶段 vs. 应用阶段）

这两个维度的交叉产生**四种且仅四种**文档类型：

```text
                 ACQUISITION          APPLICATION
              ┌─────────────────┬─────────────────┐
   ACTION     │   Tutorials     │  How-to Guides   │
  (实践)      │   学习导向       │  目标导向         │
              │   "跟我做"      │  "如何完成X"      │
              ├─────────────────┼─────────────────┤
   COGNITION  │  Explanation    │   Reference      │
  (认知)      │   理解导向       │  信息导向         │
              │   "为什么这样"   │  "X是什么"       │
              └─────────────────┴─────────────────┘
```

这不是经验性的分类，而是从用户需求的两个正交维度**推导**出来的完备分区——
不多不少，恰好四种。

### 2.2 Diátaxis 的关键约束

1. **每篇文档有且仅有一种类型**——不混合 tutorial 和 reference
1. **类型决定写法**——tutorial 用第二人称引导，reference 用声明式描述
1. **类型决定组织位置**——用户按需求找文档，而非按主题找
1. **复杂项目可叠加 topic 维度**——在四象限之上按领域分区

### 2.3 对本项目的适配

本项目是一个**多层次的软件平台**，有三类用户：

- **使用者**（集成 di-effect 的开发者）
- **贡献者**（参与开发的团队成员）
- **运维者**（管理部署和 CI/CD 的人）

Diátaxis 建议：当不同用户类型的需求差异大到几乎是"不同产品"时，
应以用户类型为第一维度，Diátaxis 四象限为第二维度。

---

## 3. 目标架构

### 3.1 两层组织原则

```text
Layer 1: Topic Domain（主题域）——用户是谁、关心什么
Layer 2: Diátaxis Type（文档类型）——文档服务于什么需求
```

每个 domain 内部按 Diátaxis 四象限组织。不是所有 domain 都需要四种类型——
一个 domain 可能只有 reference 和 how-to，这完全正常。

### 3.2 目标目录拓扑

```text
docs/
├── index.rst                      # Sphinx 主入口
├── conf.py                        # Sphinx 配置
├── README.md                      # 项目文档总览（唯一顶层实质文件）
│
├── getting-started/               # Domain: 入门（面向所有新用户）
│   ├── index.md                   #   landing page
│   ├── tutorial.md                #   [Tutorial] 端到端上手教程
│   ├── install.md                 #   [How-to] 安装指南
│   ├── quickstart.md              #   [How-to] 快速开始
│   └── contributing.md            #   [How-to] 贡献指南
│
├── architecture/                  # Domain: 架构（面向贡献者/深度用户）
│   ├── index.md                   #   landing page
│   ├── overview.md                #   [Explanation] 架构总览与设计哲学
│   ├── layers.md                  #   [Explanation] 五层架构与 DSL
│   ├── concurrency.md             #   [Explanation] 并发模型
│   ├── type-system.md             #   [Explanation] 类型系统
│   ├── lifecycle.md               #   [Explanation] 编译/缓存/生命周期
│   └── di-system.md               #   [Explanation] 依赖注入
│
├── guides/                        # Domain: 操作指南（面向使用者）
│   ├── index.md                   #   landing page
│   ├── data-platform/             #   Sub-domain: 数据平台
│   │   ├── index.md
│   │   ├── connectors.md          #   [How-to] 连接器配置与使用
│   │   ├── operations.md          #   [How-to] 数据操作（CDC/PIT/fusion）
│   │   ├── governance.md          #   [How-to] 数据治理与可观测
│   │   └── quant-blueprint.md     #   [Explanation] 量化平台蓝图
│   ├── usage/                     #   Sub-domain: 通用使用
│   │   ├── basic.md               #   [How-to] 基础用法
│   │   ├── advanced.md            #   [How-to] 高级用法
│   │   └── migration.md           #   [How-to] 迁移指南
│   └── performance/               #   Sub-domain: 性能
│       └── profiling.md           #   [How-to] 性能调优
│
├── reference/                     # Domain: API 与参考（面向所有用户）
│   ├── index.md                   #   landing page
│   ├── glossary.md                #   [Reference] 术语表
│   ├── style-guide.md             #   [Reference] 代码风格指南
│   ├── runbooks.md                #   [Reference] 运维手册索引
│   ├── api/                       #   [Reference] API 文档（autodoc 生成）
│   │   ├── index.rst
│   │   └── di_effect_*.rst
│   └── cli/                       #   [Reference] CLI 参考
│       └── commands.md
│
├── decisions/                     # Domain: 决策记录（面向贡献者/架构师）
│   ├── index.md                   #   landing page + 决策索引
│   ├── adr/                       #   Architecture Decision Records
│   │   ├── current/               #   活跃 ADR
│   │   └── archives/              #   归档 ADR
│   └── dec/                       #   工具/流程决策（DEC）
│       └── *.md
│
├── operations/                    # Domain: 运维（面向运维者）
│   ├── index.md                   #   landing page
│   ├── ci-contract.md             #   [Reference] CI 契约
│   ├── ci-checklist.md            #   [Reference] CI 执行清单
│   ├── agentic-workspace.md       #   [How-to] Agent 工作空间
│   └── blueprint/                 #   [Explanation] 解耦蓝图（历史参考）
│       └── *.md
│
├── planning/                      # Domain: 规划（面向项目管理）
│   ├── index.md                   #   landing page
│   ├── ecosystem/                 #   生态系统规划
│   ├── ir-execution/              #   IR 执行计划
│   └── archive/                   #   历史规划（只读）
│
├── research/                      # Domain: 研究（只读参考，有 freshness 约束）
│   ├── index.md                   #   landing page + 索引
│   ├── platform/                  #   平台研究
│   └── vendors/                   #   供应商评估
│
└── _meta/                         # DocOS 控制面（非内容）
    ├── registry.toml              #   文档注册表
    ├── contracts.toml             #   文档契约
    ├── taxonomy.toml              #   文档分类法
    └── redirects.toml             #   旧路径→新路径映射
```

### 3.3 关键设计决策

| #   | 决策                                        | 依据                                                                        |
| --- | ------------------------------------------- | --------------------------------------------------------------------------- |
| D1  | **ssot/ 目录消失**                          | "ssot" 是实现细节不是用户概念；用语义化 domain 替代                         |
| D2  | **Diátaxis 类型标注在文件内，不在目录名**   | 避免目录名过长；在文件头部 `Type: tutorial\|how-to\|reference\|explanation` |
| D3  | **最大嵌套 3 层**（domain/sub-domain/file） | Diátaxis 建议列表 ≤7 项，嵌套 ≤3 层                                         |
| D4  | **每个 domain 有且仅有一个 index.md**       | 作为 landing page，提供概述和导航                                           |
| D5  | **碎片合并为主题文档**                      | 用 H2/H3 章节替代独立文件，消除元数据开销                                   |
| D6  | **research/ 保留但加轻量治理**              | 研究文档天然是探索性的，不适合强契约                                        |
| D7  | **blueprint/ 归入 operations/**             | 它是运维历史参考，不是独立 domain                                           |

### 3.4 合并策略与行数预测

| 区域                              | 现状                       | 目标                                             | 行数变化          |
| --------------------------------- | -------------------------- | ------------------------------------------------ | ----------------- |
| ssot/core/ (85 文件, 7836 行)     | 6 种文档混杂               | architecture/ ~6 文件 + getting-started/ ~3 文件 | ~4,000 行 (-49%)  |
| ssot/guides/ (466 文件, 26005 行) | 6-8 层嵌套                 | guides/ ~15 文件                                 | ~8,000 行 (-69%)  |
| ssot/adr/ (80 文件, 10817 行)     | 已有良好结构               | decisions/adr/ 保持                              | ~10,800 行 (不变) |
| ssot/dec/ (9 文件, 431 行)        | 已有良好结构               | decisions/dec/ 保持                              | ~430 行 (不变)    |
| ssot/planning/ (52 文件, 2843 行) | 基本合理                   | planning/ 保持                                   | ~2,800 行 (不变)  |
| research/ (250 文件, 6146 行)     | 无治理                     | research/ + index + freshness                    | ~6,200 行 (+1%)   |
| blueprint/ (21 文件, 1645 行)     | 独立目录                   | operations/blueprint/                            | ~1,600 行 (不变)  |
| docs/ 顶层 (15 文件, ~750 行)     | stub + 实质混杂            | 归入各 domain                                    | ~500 行 (-33%)    |
| **总计**                          | **~1000 文件, ~60,000 行** | **~200 文件, ~34,000 行**                        | **-43%**          |

---

## 4. DocOS 控制面

### 4.1 文档元数据（每个 .md 文件头部）

```yaml
---
title: "五层架构与 DSL 设计"
type: explanation          # tutorial | how-to | reference | explanation
domain: architecture       # 所属 domain
status: active             # draft | active | stale | archived
owner: architecture-committee
last_updated: 2026-03-22
review_after: 2026-06-22   # 3个月后必须 review
---
```

**强制字段**：title, type, domain, status, last_updated
**可选字段**：owner, review_after（L1/L2 domain 强制）

### 4.2 文档生命周期状态机

```text
  draft ──────→ active ──────→ stale ──────→ archived
    │              ↑                            │
    │              └────────── revive ───────────┘
    └── 7天未激活 → 自动删除提案
```

| 状态     | 含义                       | 自动转换条件                    |
| -------- | -------------------------- | ------------------------------- |
| draft    | 新建，内容未完成           | 7 天内未变为 active → 触发告警  |
| active   | 正常维护中                 | —                               |
| stale    | 超过 review_after 未更新   | review_after 到期 → 自动标记    |
| archived | 只读，移入 domain/archive/ | stale 状态持续 14 天 → 候选归档 |

### 4.3 契约分级

| 级别          | 适用 domain                     | 必需字段                             | 违规后果          |
| ------------- | ------------------------------- | ------------------------------------ | ----------------- |
| L1 (strict)   | architecture/, decisions/       | 全部 6 字段 + review_after           | 阻断合并          |
| L2 (standard) | guides/, operations/, planning/ | title + type + status + last_updated | 阻断合并          |
| L3 (light)    | research/, getting-started/     | title + last_updated                 | 警告 + 自动 issue |
| L4 (exempt)   | \_meta/, api/ (auto-generated)  | 无                                   | 无                |

### 4.4 门禁链路

```text
Pre-commit (本地)
  ├── check_doc_format       # EOF, line-breaks, encoding
  └── check_doc_frontmatter  # 元数据字段完整性（新增）

CI-fast (PR 检查)
  ├── check_doc_registry     # 全量：每个 .md 必须在 registry.toml
  ├── check_doc_contracts    # 按 L1-L4 校验元数据
  ├── check_doc_naming       # 文件命名规范
  ├── check_doc_freshness    # stale 检测
  ├── check_doc_depth        # 嵌套 ≤3 层（新增）
  └── check_doc_orphan       # .md 不在 registry 中报错（新增）

CI-full (合并前)
  ├── check_doc_uniqueness   # 标题唯一性
  ├── check_doc_size         # soft=500 / hard=750（architecture/ 放宽到 900）
  ├── check_doc_anchors      # 内部链接有效性
  ├── check_doc_type_purity  # Diátaxis 类型纯度（新增）
  └── sphinx-build -W        # 文档站构建（fail_on_warning）
```

### 4.5 新增检查工具

#### check_doc_depth（嵌套深度检查）

```text
规则：从 docs/ 起算，.md 文件路径深度 ≤ 3 层
      即 docs/domain/sub-domain/file.md 是最深允许
违规：ERROR，阻断合并
豁免：research/（允许 4 层）、_meta/
```

#### check_doc_orphan（孤儿文件检查）

```text
规则：docs/ 下每个 .md 文件必须在 registry.toml 中有记录
违规：ERROR，阻断合并
豁免：_build/、_meta/、index.md（自动注册）
```

#### check_doc_frontmatter（前置元数据检查）

```text
规则：每个 .md 文件必须有 YAML frontmatter，包含契约级别要求的字段
违规：按契约级别决定（L1/L2 = ERROR，L3 = WARNING）
```

#### check_doc_type_purity（Diátaxis 类型纯度检查）

```text
规则：type=tutorial 的文档不应包含 reference 风格的 API 列表
      type=reference 的文档不应包含 tutorial 风格的叙事引导
      通过关键词模式匹配 + 启发式评分
违规：WARNING（辅助性检查，不阻断）
```

---

## 5. SDD + DocOS 完整链路

```text
开发者视角的完整工作流：

1. 需求/想法
   │
   ├─→ OpenSpec /opsx:propose
   │     └─→ openspec/changes/<slug>/proposal.md
   │
2. 评审 + 规范
   │
   ├─→ 编写/更新 delta specs
   │     └─→ openspec/changes/<slug>/specs/
   │
3. 实现
   │
   ├─→ 代码变更 + 测试
   │
4. 文档同步（DocOS 链路）
   │
   ├─→ 创建/更新对应 domain 文档
   │     ├── 选择正确的 Diátaxis 类型
   │     ├── 填写 frontmatter 元数据
   │     ├── 更新 last_updated
   │     └── 确保 registry.toml 覆盖
   │
   ├─→ Pre-commit gates（本地即时反馈）
   │     ├── format ✓
   │     └── frontmatter ✓
   │
   ├─→ CI gates（PR 检查）
   │     ├── registry + contracts + naming + freshness ✓
   │     ├── depth + orphan ✓
   │     └── sphinx-build ✓
   │
5. 归档
   │
   ├─→ OpenSpec /opsx:archive
   └─→ DocOS lifecycle（stale → archive 自动化）
```

---

## 6. 实施路线图

### Phase 0 — 基础设施（1~2 天）

- [ ] 创建 docs/\_meta/redirects.toml（旧路径→新路径映射）
- [ ] 实现 check_doc_depth 检查脚本
- [ ] 实现 check_doc_orphan 检查脚本
- [ ] 实现 check_doc_frontmatter 检查脚本
- [ ] 更新 registry.toml schema 增加 type/domain 字段

### Phase 1 — 顶层归位 + domain 创建（3~5 天）

- [ ] 创建目标 domain 目录（getting-started/, architecture/, guides/, reference/, operations/）
- [ ] docs/ 顶层 7 个 stub 文件删除，内容归入对应 domain
- [ ] docs/ 顶层 6 个实质文件归入对应 domain
- [ ] blueprint/ 21 文件移入 operations/blueprint/
- [ ] ssot/dec/ 移入 decisions/dec/
- [ ] ssot/adr/ 移入 decisions/adr/
- [ ] 每个 domain 创建 index.md landing page
- [ ] redirects.toml 记录所有旧路径

### Phase 2 — ssot/core 碎片合并（1 周）

- [ ] 85 个碎片按 Diátaxis 类型分类
- [ ] Tutorial 类：合并为 getting-started/tutorial.md
- [ ] Explanation 类：合并为 architecture/ 下 5~6 个主题文档
- [ ] Reference 类：合并为 reference/ 下对应文档
- [ ] How-to 类：合并为 guides/ 或 getting-started/ 下对应文档
- [ ] 所有合并文档添加 frontmatter 元数据
- [ ] registry.toml 更新

### Phase 3 — ssot/guides 碎片合并（2 周）

- [ ] data-platform/ 288 碎片按主题合并为 ~6 文档
- [ ] usage/ 54 碎片合并为 ~3 文档
- [ ] reference/ 84 碎片合并为 ~5 文档
- [ ] design/ 15 碎片合并为 ~2 文档
- [ ] perf/ 22 碎片合并为 ~1 文档
- [ ] 合并后最大嵌套 ≤ 3 层
- [ ] registry.toml 全量更新

### Phase 4 — research 纳入治理 + Portal 建成（1 周）

- [ ] research/ 250 文件添加轻量 frontmatter（title + last_updated）
- [ ] research/index.md 索引页
- [ ] Sphinx portal 建成（landing page + 导航）
- [ ] autodoc 生成核心 packages API 文档
- [ ] sphinx-build -W 纳入 CI
- [ ] ssot/ 目录正式退役（内容已分散到语义化 domain）

### Phase 5 — 固化（持续）

- [ ] 淘汰机制上线（freshness → stale → archive 自动化）
- [ ] check_doc_type_purity 实现并启用
- [ ] 文档数量稳定在 ~200
- [ ] 每个 domain index 从 registry 自动生成
- [ ] 季度性文档健康报告

---

## 7. 量化目标

| 指标                | 当前    | Phase 1 后 | Phase 4 后 | 终态    |
| ------------------- | ------- | ---------- | ---------- | ------- |
| 总文档数            | ~1000   | ~950       | ~200       | ~200    |
| 总行数              | ~60,000 | ~58,000    | ~34,000    | ~34,000 |
| 治理覆盖率          | 70%     | 100%       | 100%       | 100%    |
| 最大嵌套深度        | 8 层    | 4 层       | 3 层       | 3 层    |
| Diátaxis 类型标注率 | 0%      | 30%        | 100%       | 100%    |
| Sphinx build errors | 0       | 0          | 0          | 0       |
| contracts warn_only | 0/5     | 0/5        | 0/5        | 0/5     |
| 盲区文件数          | ~300    | 0          | 0          | 0       |
| stale 自动检测      | ✗       | ✗          | ✓          | ✓       |
| Portal 可部署       | ✗       | ✗          | ✓          | ✓       |

---

## 8. 与 OpenSpec 的关系

DocOS 和 OpenSpec 是两个正交的系统：

- **OpenSpec** 管理**变更**（change proposals, delta specs, archive）
- **DocOS** 管理**文档**（分类、生命周期、质量门禁）

它们的交互点：

1. OpenSpec change 可能包含文档变更 → DocOS 门禁在 CI 中校验
1. OpenSpec specs 描述系统应有行为 → architecture/ 文档解释设计决策
1. OpenSpec archive 记录历史变更 → planning/archive/ 记录历史规划

两者不重叠、不冲突，各自守护自己的领域。
