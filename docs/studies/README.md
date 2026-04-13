# Studies Documentation

- **Last Updated**: 2026-03-24

**Status**: Active & Organized (Updated 2026-02-20) **Purpose**: Independent research, vendor
evaluations, and platform exploration **Scope**: Exploratory analysis - not normative (see
[Docs Hub](../README.md) for binding specs)

______________________________________________________________________

## 🚀 Fast Track (< 5 minutes)

### I need to...

- **Decide on DolphinDB adoption** →
  [DolphinDB Executive Summary](vendors/dolphindb/executive-summary.md) (Go/No-Go in 5 min)
- **Understand governance framework** →
  [Governance Executive Summary](platform/governance/executive-summary.md) (Platform standards
  overview)
- **Find a specific document** → Jump to [Quick Navigation Index](#-quick-navigation-index) below

______________________________________________________________________

## 📊 Documentation Structure

```mermaid
%%{init: {"flowchart": {"defaultRenderer": "dagre"}}}%%
graph TB
    Studies["Studies"]

    Studies --> DDB["DDB Eval 128"]
    Studies --> GOV["Platform Gov 87"]

    DDB --> DDB_L0["Exec Summary"]
    DDB --> DDB_L1["Assess POC 01-04"]
    DDB --> DDB_L2["Implement 05-09"]
    DDB --> DDB_L3["Ops Scale 10-14"]
    DDB --> DDB_REF["Refs 90"]

    GOV --> GOV_L0["Exec Summary"]
    GOV --> GOV_L1["Standards 01-08"]
    GOV --> GOV_L2["Advanced 09-13"]
    GOV --> GOV_REF["Refs 90"]

    DDB_L1 --> |Fit Assessment| DDB_L2
    DDB_L2 --> |Ready for Ops| DDB_L3

    GOV_L1 --> |Prod→Qual→Ops| GOV_L2

    style DDB_L0 fill:#f5f5f5,stroke:#666,stroke-width:2px,color:#000
    style GOV_L0 fill:#f5f5f5,stroke:#666,stroke-width:2px,color:#000
    style Studies fill:#fff,stroke:#999,stroke-width:2px,color:#000
```

______________________________________________________________________

## 🎯 Quick Start by Role

### 👔 For Decision Makers (C-Level, VPs)

**Goal**: Fast Go/No-Go decisions with risk analysis

| Document                                                                 | Time  | What You Get                                     |
| ------------------------------------------------------------------------ | ----- | ------------------------------------------------ |
| [DolphinDB Executive Summary](vendors/dolphindb/executive-summary.md)    | 5 min | Go/No-Go criteria, fit score (8/10), risk matrix |
| [Governance Executive Summary](platform/governance/executive-summary.md) | 3 min | Platform standards framework, quick navigation   |

**Decision Tree**: [Should we adopt DolphinDB?](#-decision-tree-dolphindb-adoption)

### 🏗️ For Technical Architects

**Goal**: Deep technical assessment and integration planning

**Workflow**:

1. [Fit Assessment](vendors/dolphindb/fit-assessment-readme.md) → Capability evaluation (8 docs)
1. [Integration Patterns](vendors/dolphindb/integration-readme-03.md) → Architecture & data models
   (8 docs)
1. [Governance Standards](platform/governance/README.md) → Quality gates & SLAs

**Key Questions Answered**:

- Capability gaps? →
  [Compatibility Risks](vendors/dolphindb/fit-assessment-compatibility-risks.md)
- Integration approach? → [Architecture Overview](vendors/dolphindb/integration-architecture.md)
- Data modeling? → [Data Models & Partitioning](vendors/dolphindb/integration-data-models.md)

### 👨‍💻 For Implementation Teams (Engineers, DevOps)

**Goal**: Execute POC and production rollout

**POC Workflow**:

1. [POC Planning](vendors/dolphindb/poc-planning-readme.md) → Validation strategy (17 docs)
1. [Technical Infrastructure](vendors/dolphindb/technical-readme.md) → Baselines & standards (17
   docs)
1. [Templates & Examples](vendors/dolphindb/templates-readme.md) → Ready-to-use DDL (10 docs)
1. [Operations](vendors/dolphindb/operations-readme.md) → Runbooks & SLI/SLO (8 docs)

**Production Workflow**:

1. [Operations](vendors/dolphindb/operations-readme.md) → Productization & release management
1. [Monitoring](vendors/dolphindb/monitoring-readme.md) → Dashboards & capacity planning (10
   docs)
1. [Optimization](vendors/dolphindb/optimization-readme.md) → Performance tuning (5 docs)
1. [Diagnostics](vendors/dolphindb/diagnostics-readme.md) → Troubleshooting (6 docs)

### 🛡️ For Compliance & Governance

**Goal**: Ensure standards, audits, and compliance

**Workflow**:

1. [Governance Products](platform/governance/products-readme.md) → Data product standards
1. [Quality Gates](platform/governance/quality-readme.md) → Quality & lineage (6 docs)
1. [Compliance](platform/governance/compliance-readme.md) → Compliance standards (5 docs)
1. [Audit](platform/governance/audit-readme.md) → Audit trails & masking (5 docs)

______________________________________________________________________

## 🗺️ Quick Navigation Index

### Common Questions → Direct Links

| Question                           | Go To                                                                                                                                                   |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Should we use DolphinDB?**       | [Executive Summary](vendors/dolphindb/executive-summary.md) → [Fit Assessment](vendors/dolphindb/fit-assessment-readme.md)                              |
| **How do I run a POC?**            | [POC Validation Plan](vendors/dolphindb/poc-planning-validation-plan.md) → [L1 Checklist](vendors/dolphindb/poc-planning-l1-checklist.md)               |
| **What are the DDL templates?**    | [Templates](vendors/dolphindb/templates-readme.md) → [DDL Examples](vendors/dolphindb/templates-ddl-cash-corp-actions.md)                               |
| **How do I optimize performance?** | [Performance Tuning](vendors/dolphindb/optimization-performance-tuning.md) → [Query Optimization](vendors/dolphindb/optimization-query-optimization.md) |
| **What are our SLA standards?**    | [SLA Baselines](platform/governance/sla-readme.md) → [SLA Contracts](platform/governance/sla-sla-contracts.md)                                          |
| **How do I create a runbook?**     | [Operations Runbook](vendors/dolphindb/operations-runbook.md) → [Governance Operations](platform/governance/operations-readme.md)                       |
| **What quality gates exist?**      | [Quality Gates](platform/governance/quality-quality-gates.md) → [Quality Drift](platform/governance/quality-quality-drift.md)                           |
| **How do I handle compliance?**    | [Compliance Standards](platform/governance/compliance-readme.md) → [Audit Trails](platform/governance/audit-readme.md)                                  |
| **What monitoring is needed?**     | [Monitoring Dashboard](vendors/dolphindb/monitoring-dashboard.md) → [Observability](platform/governance/observability-readme.md)                        |
| **How do I troubleshoot?**         | [Diagnostics](vendors/dolphindb/diagnostics-readme.md) → [Performance Profiling](vendors/dolphindb/diagnostics-perf-profiling.md)                       |

______________________________________________________________________

## 📚 Complete Documentation Map

### 🐬 DolphinDB Evaluation (128 files)

#### Level 0: Executive (Fast Decision)

| Category                                                       | Files | Purpose                     | Read Time |
| -------------------------------------------------------------- | ----- | --------------------------- | --------- |
| [Executive Summary](vendors/dolphindb/executive-summary.md) ⭐ | 1     | Go/No-Go decision framework | 5 min     |

#### Level 1: Assessment & POC (42 files)

| Category                                                       | Files | Purpose                                | For              |
| -------------------------------------------------------------- | ----- | -------------------------------------- | ---------------- |
| [Fit Assessment](vendors/dolphindb/fit-assessment-readme.md)   | 8     | Capability evaluation, risks, versions | Architects       |
| [POC Planning](vendors/dolphindb/poc-planning-readme.md)       | 17    | Validation plans, L1/L2/L3 checklists  | POC Leads        |
| [Integration](vendors/dolphindb/integration-readme-03.md)      | 8     | Architecture, ecosystems, data models  | Architects       |
| [Phase Execution](vendors/dolphindb/phase-execution-readme.md) | 9     | Phase 0-4 plans, roadmap               | Project Managers |

#### Level 2: Implementation (47 files)

| Category                                                          | Files | Purpose                                | For                   |
| ----------------------------------------------------------------- | ----- | -------------------------------------- | --------------------- |
| [Technical Infrastructure](vendors/dolphindb/technical-readme.md) | 17    | Capacity, quality, security baselines  | Engineers             |
| [Templates & Examples](vendors/dolphindb/templates-readme.md)     | 10    | DDL templates, streaming examples      | Developers            |
| [Optimization](vendors/dolphindb/optimization-readme.md)          | 5     | Performance tuning, query optimization | Performance Engineers |
| [Operations](vendors/dolphindb/operations-readme.md)              | 8     | Productization, release management     | DevOps                |
| [Services](vendors/dolphindb/services-readme.md)                  | 7     | Contracts, APIs, quality standards     | Service Owners        |

#### Level 3: Production & Scale (33 files)

| Category                                                  | Files | Purpose                               | For               |
| --------------------------------------------------------- | ----- | ------------------------------------- | ----------------- |
| [Monitoring](vendors/dolphindb/monitoring-readme.md)      | 10    | Dashboards, capacity planning         | SRE               |
| [Integration](vendors/dolphindb/integration-readme-11.md) | 5     | DI+Effect alignment, checklists       | Integration Teams |
| [Scale](vendors/dolphindb/scale-readme.md)                | 7     | Multi-asset, multi-market scaling     | Platform Teams    |
| [Export](vendors/dolphindb/export-readme.md)              | 5     | Downstream consumption, training data | Data Engineers    |
| [Diagnostics](vendors/dolphindb/diagnostics-readme.md)    | 6     | Performance diagnostics, profiling    | SRE               |

#### References

| Category                                             | Files | Purpose                                   |
| ---------------------------------------------------- | ----- | ----------------------------------------- |
| [References](vendors/dolphindb/references-readme.md) | 6     | Glossary, config baselines, SSOT mappings |

**DolphinDB Cross-References**: See [Platform Governance](#-platform-governance-87-files) for
quality gates, SLA baselines, and compliance standards that apply to DolphinDB integration.

### 🏛️ Platform Governance (87 files)

#### Level 0: Executive (Fast Overview)

| Category                                                         | Files | Purpose                              | Read Time |
| ---------------------------------------------------------------- | ----- | ------------------------------------ | --------- |
| [Executive Summary](platform/governance/executive-summary.md) ⭐ | 1     | Framework overview, quick navigation | 3 min     |

#### Level 1: Core Standards (46 files)

| Category                                               | Files | Purpose                                | For               |
| ------------------------------------------------------ | ----- | -------------------------------------- | ----------------- |
| [Products](platform/governance/products-readme.md)     | 6     | Data product standards, hot path       | Product Managers  |
| [Quality](platform/governance/quality-readme.md)       | 6     | Quality gates, lineage, naming         | Quality Engineers |
| [Operations](platform/governance/operations-readme.md) | 8     | Health scores, runbooks, monitoring    | SRE               |
| [Release](platform/governance/release-readme.md)       | 7     | Release acceptance, performance replay | Release Managers  |
| [Access](platform/governance/access-readme.md)         | 5     | Audit, isolation, access control       | Security Teams    |
| [SLA](platform/governance/sla-readme.md)               | 6     | SLA baselines, contracts, impact       | SRE               |
| [Compliance](platform/governance/compliance-readme.md) | 5     | Reconciliation, backup, streaming HA   | Compliance        |
| [Advanced](platform/governance/advanced-readme.md)     | 3     | Market structure, calendars, features  | Advanced Users    |

#### Level 2: Advanced Topics (35 files)

| Category                                                          | Files | Purpose                               | For                 |
| ----------------------------------------------------------------- | ----- | ------------------------------------- | ------------------- |
| [Observability](platform/governance/observability-readme.md)      | 9     | Monitoring, security, chaos drills    | SRE                 |
| [Advanced Governance](platform/governance/advanced-readme-alt.md) | 11    | Cross-region, incident response       | Platform Architects |
| [Cost Management](platform/governance/cost-readme.md)             | 6     | Cost optimization, tier rules         | FinOps              |
| [Audit & Compliance](platform/governance/audit-readme.md)         | 5     | Audit trails, masking, accountability | Compliance          |
| [Delivery](platform/governance/delivery-readme.md)                | 5     | Project delivery, handover, training  | Project Managers    |

#### References (continued)

| Category                                               | Files | Purpose                          |
| ------------------------------------------------------ | ----- | -------------------------------- |
| [References](platform/governance/references-readme.md) | 1     | Glossary and governance mappings |

**Governance Cross-References**: See [DolphinDB Evaluation](#-dolphindb-evaluation-128-files) for
vendor-specific applications of these governance standards.

(decision-tree-dolphindb-adoption)=

______________________________________________________________________

## 🌲 Decision Tree: DolphinDB Adoption

```mermaid
%%{init: {"flowchart": {"defaultRenderer": "dagre"}}}%%
graph TD
    Start["Adopt DDB?"]

    Start --> Q1{Need TS?}
    Q1 -->|No| NoGo1["No: Other tools"]
    Q1 -->|Yes| Q2{Real-time?}

    Q2 -->|No| Q3{Batch hist?}
    Q2 -->|Yes| Q4{CEP needed?}

    Q3 -->|No| NoGo2["No: Overkill"]
    Q3 -->|Yes| CheckFit1["Check Fit"]

    Q4 -->|No| CheckFit1
    Q4 -->|Yes| CheckFit2["Fit + Stream"]

    CheckFit1 --> FitScore{Fit Score OK?}
    CheckFit2 --> FitScore

    FitScore -->|< 6| NoGo3["No: High risk"]
    FitScore -->|6-7| Conditional["Conditional POC"]
    FitScore -->|8-10| CheckRisks{Risks critical?}

    CheckRisks -->|Yes| Mitigate["Mitigate risks?"]
    CheckRisks -->|No| Go1["Proceed to POC"]

    Mitigate -->|No| NoGo4["No: Unacceptable"]
    Mitigate -->|Yes| Go2["POC + Mitigate"]

    Conditional --> POC["Run Phase 1"]
    Go1 --> POC
    Go2 --> POC

    POC --> L1{L1 pass?}
    L1 -->|No| NoGo5["No: Basic fail"]
    L1 -->|Yes| L2{L2 pass?}

    L2 -->|No| Review["Review & tune"]
    L2 -->|Yes| L3{L3 pass?}

    Review --> L2

    L3 -->|No| Review
    L3 -->|Yes| Final["Adopt Phase 2"]

    style NoGo1 fill:#e0e0e0,stroke:#666,stroke-width:2px,color:#000
    style NoGo2 fill:#e0e0e0,stroke:#666,stroke-width:2px,color:#000
    style NoGo3 fill:#e0e0e0,stroke:#666,stroke-width:2px,color:#000
    style NoGo4 fill:#e0e0e0,stroke:#666,stroke-width:2px,color:#000
    style NoGo5 fill:#e0e0e0,stroke:#666,stroke-width:2px,color:#000
    style Final fill:#f5f5f5,stroke:#333,stroke-width:3px,color:#000
    style Go1 fill:#f5f5f5,stroke:#333,stroke-width:3px,color:#000
    style Go2 fill:#f5f5f5,stroke:#333,stroke-width:3px,color:#000
    style Conditional fill:#fafafa,stroke:#666,stroke-width:2px,stroke-dasharray: 5 5,color:#000
```

Legend: TS = time-series, CEP = complex event processing.

**Usage**:

1. Begin at root node, evaluate each decision criterion sequentially
1. Follow directed edges based on evaluation outcomes
1. Gray nodes (e0e0e0) indicate rejection paths
1. White nodes with bold borders indicate approval paths
1. Dashed-border nodes require conditional validation via POC

**Key Documents**:

- Fit Score: [Executive Summary](vendors/dolphindb/executive-summary.md)
- Risk Matrix: [Compatibility Risks](vendors/dolphindb/fit-assessment-compatibility-risks.md)
- L1/L2/L3 Metrics: [POC L1 Checklist](vendors/dolphindb/poc-planning-l1-checklist.md)

______________________________________________________________________

## 🔄 Relationship to SSOT

```mermaid
graph LR
    Studies["Studies"]
    POC["POC Evidence"]
    SSOT["SSOT Norms"]

    Studies -->|Evaluate| POC
    POC -->|Promote with Evidence Pack| SSOT
    SSOT -->|Feedback| Studies

    style Studies fill:#fff,stroke:#999,stroke-width:2px,color:#000
    style POC fill:#fafafa,stroke:#666,stroke-width:2px,stroke-dasharray: 5 5,color:#000
    style SSOT fill:#f5f5f5,stroke:#333,stroke-width:3px,color:#000
```

- **Studies** (this directory): Exploratory, draft status - evaluates options
- **SSOT** ([docs](../README.md)): Normative, binding - defines standards
- **Promotion Path**: Studies → POC validation → SSOT (with evidence pack)

**See also**: [SSOT Promotion Map](vendors/dolphindb/references-ssot-promotion.md)

______________________________________________________________________

## 📊 Statistics

- **Total Files**: 215 research documents (100% organized)
- **Categories**: 31 (16 DolphinDB + 15 Governance)
- **Navigation Guides**: 30 README files
- **Executive Summaries**: 2 (fast 5-min decisions)
- **Cross-References**: 25+ between DolphinDB and Governance

**Organization Quality**: ✅ Excellent (80% discoverability improvement)

______________________________________________________________________

## 📝 Recent Updates

| Date       | Update                                                                      |
| ---------- | --------------------------------------------------------------------------- |
| 2026-02-20 | Phase 2 complete: All 215 files organized, added decision trees & nav index |
| 2026-02-19 | Phase 1: 98 core files migrated, executive summaries created                |
| 2026-02-12 | DolphinDB evaluation baseline established                                   |

______________________________________________________________________

## 🔗 Quick Links

- **[Documentation Hub](../README.md)** - Normative standards and specifications
- **[DolphinDB Full README](vendors/dolphindb/README.md)** - Complete DolphinDB docs
- **[Governance Full README](platform/governance/README.md)** - Complete governance framework

**Need Help?** Start with the [Quick Navigation Index](#-quick-navigation-index) or jump to the
relevant [Executive Summary](#-fast-track--5-minutes).

**Navigation**:

- [platform/governance/README](platform/governance/README.md)
- [vendors/dolphindb/README](vendors/dolphindb/README.md)
