# Platform Governance Framework

- **Last Updated**: 2026-03-24

**Status**: Active & Organized (Updated 2026-02-20) **Purpose**: Data platform governance standards,
quality gates, and operational procedures **Scope**: Platform-wide governance - applies to all data
products and services

______________________________________________________________________

## 🚀 Fast Start

- **For Quick Overview**: [Executive Summary](executive-summary.md) (3 min) - Framework overview
  by role
- **For Standards Lookup**: See [Quick Navigation](#-quick-navigation-by-need) below
- **For DolphinDB Integration**: See
  [Cross-References to DolphinDB](#-cross-references-dolphindb-integration) section

______________________________________________________________________

## 📚 Complete Framework

### 🎯 Level 0: Executive Overview

| Document                                     | Purpose                                | Audience | Time  |
| -------------------------------------------- | -------------------------------------- | -------- | ----- |
| [Executive Summary](executive-summary.md) ⭐ | Framework overview, navigation by role | All      | 3 min |

### 📋 Level 1: Core Standards (46 files)

#### Products & Quality

| Category                       | Files | What It Covers                                                       | Who Uses It                       |
| ------------------------------ | ----- | -------------------------------------------------------------------- | --------------------------------- |
| [Products](products-readme.md) | 6     | Data product definitions, hot path standards, PIT semantics          | Product Managers, Architects      |
| [Quality](quality-readme.md)   | 6     | Quality gates, lineage tracking, naming conventions, drift detection | Quality Engineers, Data Engineers |

#### Operations & Release

| Category                           | Files | What It Covers                                                     | Who Uses It              |
| ---------------------------------- | ----- | ------------------------------------------------------------------ | ------------------------ |
| [Operations](operations-readme.md) | 8     | Health scores, runbooks, risk monitoring, drills                   | SRE, Operations Teams    |
| [Release](release-readme.md)       | 7     | Release acceptance criteria, performance replay, capacity planning | Release Managers, DevOps |

#### Access & SLA

| Category                   | Files | What It Covers                                         | Who Uses It                |
| -------------------------- | ----- | ------------------------------------------------------ | -------------------------- |
| [Access](access-readme.md) | 5     | Audit trails, isolation policies, query/job governance | Security Teams, Compliance |
| [SLA](sla-readme.md)       | 6     | SLA baselines, contracts, change impact assessment     | SRE, Product Managers      |

#### Compliance & Advanced

| Category                           | Files | What It Covers                                                    | Who Uses It                 |
| ---------------------------------- | ----- | ----------------------------------------------------------------- | --------------------------- |
| [Compliance](compliance-readme.md) | 5     | Reconciliation pipelines, backup/restore, streaming HA            | Compliance, Data Engineers  |
| [Advanced](advanced-readme.md)     | 3     | Market structure, calendar alignment, feature service consistency | Advanced Users, Quant Teams |

### 🔧 Level 2: Advanced Topics (35 files)

#### Observability & Advanced Governance

| Category                                      | Files | What It Covers                                                     | Who Uses It              |
| --------------------------------------------- | ----- | ------------------------------------------------------------------ | ------------------------ |
| [Observability](observability-readme.md)      | 9     | Feature monitoring, tenant onboarding, chaos drills, data map sync | SRE, Platform Engineers  |
| [Advanced Governance](advanced-readme-alt.md) | 11    | Cross-region strategies, incident response, lifecycle management   | Platform Architects, SRE |

#### Cost, Audit & Delivery

| Category                              | Files | What It Covers                                                    | Who Uses It                      |
| ------------------------------------- | ----- | ----------------------------------------------------------------- | -------------------------------- |
| [Cost Management](cost-readme.md)     | 6     | Cost anomaly alerts, tier rules, workload classification          | FinOps, Platform Teams           |
| [Audit & Compliance](audit-readme.md) | 5     | Accountability, API compatibility, data masking/sampling          | Compliance, Security             |
| [Delivery](delivery-readme.md)        | 5     | Project deliverables, operations handover, pilot launch, training | Project Managers, Delivery Teams |

### 📖 References

| Category                           | Files | Purpose                                            |
| ---------------------------------- | ----- | -------------------------------------------------- |
| [References](references-readme.md) | 1     | Glossary, governance mappings, reference materials |

______________________________________________________________________

## 🗺️ Quick Navigation by Need

### I need to...

| Task                               | Documents to Read                                                                                                     |
| ---------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| **Define a new data product**      | [Products: Hot Path](products-hot-path.md) → [Products: Batch](products-batch.md)                                     |
| **Set up quality gates**           | [Quality: Gates](quality-quality-gates.md) → [Quality: Drift Detection](quality-quality-drift.md)                     |
| **Create an SLA**                  | [SLA: Baselines](sla-sla-baselines.md) → [SLA: Contracts](sla-sla-contracts.md)                                       |
| **Write a runbook**                | [Operations: Runbooks](operations-runbook-template.md) → [Operations: Health Score](operations-health-score.md)       |
| **Plan a release**                 | [Release: Acceptance](release-release-acceptance.md) → [Release: Performance Replay](release-performance-replay.md)   |
| **Implement access controls**      | [Access: Isolation](access-isolation.md) → [Access: Query Governance](access-query-governance.md)                     |
| **Handle compliance requirements** | [Compliance](compliance-readme.md) → [Audit](audit-readme.md)                                                         |
| **Set up monitoring**              | [Observability](observability-readme.md) → [Operations: Health Score](operations-health-score.md)                     |
| **Manage costs**                   | [Cost: Anomaly Alerts](cost-anomaly-alerts.md) → [Cost: Tier Rules](cost-tier-rules.md)                               |
| **Handle incidents**               | [Advanced: Incident Response](advanced-incident-response.md) → [Operations: Runbooks](operations-runbook-template.md) |

______________________________________________________________________

## 📊 Governance Workflows

### Workflow 1: New Data Product Launch

```mermaid
%%{init: {"flowchart": {"defaultRenderer": "dagre"}}}%%
graph LR
    Define["Define Standards"]
    Quality["Quality Gates"]
    SLA["Define SLA"]
    Release["Release Accept"]
    Monitor["Monitor Ops"]

    Define --> Quality
    Quality --> SLA
    SLA --> Release
    Release --> Monitor

    Define -.-> |01_products| P[Product Docs]
    Quality -.-> |02_quality| Q[Quality Docs]
    SLA -.-> |06_sla| S[SLA Docs]
    Release -.-> |04_release| R[Release Docs]
    Monitor -.-> |03_operations| O[Ops Docs]

    style Define fill:#fff,stroke:#999,stroke-width:2px,color:#000
    style Quality fill:#fff,stroke:#999,stroke-width:2px,color:#000
    style SLA fill:#fff,stroke:#999,stroke-width:2px,color:#000
    style Release fill:#fafafa,stroke:#666,stroke-width:2px,stroke-dasharray: 5 5,color:#000
    style Monitor fill:#f5f5f5,stroke:#333,stroke-width:3px,color:#000
```

**Steps**:

1. **Define** using [Products](products-readme.md) standards
1. **Quality Gates** from [Quality](quality-readme.md) framework
1. **SLA Definition** per [SLA](sla-readme.md) baselines
1. **Release** following [Release](release-readme.md) acceptance criteria
1. **Monitor** with [Operations](operations-readme.md) runbooks

### Workflow 2: Compliance & Audit

```mermaid
%%{init: {"flowchart": {"nodeSpacing": 56.0, "padding": 12.0, "rankSpacing": 68.0}}}%%
graph TD
    Access["Access Setup"]
    Audit["Audit Trail"]
    Compliance["Compliance"]
    Review["Periodic Review"]

    Access --> Audit
    Audit --> Compliance
    Compliance --> Review
    Review -.-> Access

    Access -.-> |05_access| AC[Access Docs]
    Audit -.-> |12_audit| AU[Audit Docs]
    Compliance -.-> |07_compliance| CO[Compliance Docs]

    style Access fill:#fff,stroke:#999,stroke-width:2px,color:#000
    style Audit fill:#fff,stroke:#999,stroke-width:2px,color:#000
    style Compliance fill:#fafafa,stroke:#666,stroke-width:2px,stroke-dasharray: 5 5,color:#000
    style Review fill:#f5f5f5,stroke:#333,stroke-width:3px,color:#000
```

**Steps**:

1. **Access Control**: [Access](access-readme.md) isolation & governance
1. **Audit**: [Audit](audit-readme.md) accountability & masking
1. **Compliance**: [Compliance](compliance-readme.md) standards
1. **Review**: Periodic audits and updates

### Workflow 3: Incident Response

```mermaid
%%{init: {"flowchart": {"defaultRenderer": "dagre"}}}%%
graph LR
    Detect["Detect Anom"]
    Assess["Assess Impact"]
    Respond["Run Runbook"]
    Resolve["Resolve Docs"]

    Detect --> Assess
    Assess --> Respond
    Respond --> Resolve

    Detect -.-> |09_observability| OB[Monitoring]
    Assess -.-> |06_sla| SLA[SLA Impact]
    Respond -.-> |03_operations| RB[Runbooks]
    Resolve -.-> |10_advanced| IR[Incident Response]

    style Detect fill:#e0e0e0,stroke:#666,stroke-width:2px,color:#000
    style Assess fill:#fafafa,stroke:#666,stroke-width:2px,stroke-dasharray: 5 5,color:#000
    style Respond fill:#fff,stroke:#999,stroke-width:2px,color:#000
    style Resolve fill:#f5f5f5,stroke:#333,stroke-width:3px,color:#000
```

**Steps**:

1. **Detect**: [Observability](observability-readme.md) monitoring
1. **Assess**: [SLA](sla-readme.md) impact analysis
1. **Respond**: [Operations](operations-readme.md) runbooks
1. **Resolve**: [Advanced](advanced-readme-alt.md) incident response

______________________________________________________________________

## 🔗 Cross-References: DolphinDB Integration

These governance standards apply to DolphinDB integration. See corresponding DolphinDB docs:

| Governance Topic             | Relevant DolphinDB Docs                                                              |
| ---------------------------- | ------------------------------------------------------------------------------------ |
| **Product Standards**        | [DolphinDB: Fit Assessment](../../vendors/dolphindb/fit-assessment-readme.md)        |
| **Quality Gates**            | [DolphinDB: POC Validation](../../vendors/dolphindb/poc-planning-validation-plan.md) |
| **Technical Infrastructure** | [DolphinDB: Technical](../../vendors/dolphindb/technical-readme.md)                  |
| **Operations & SLA**         | [DolphinDB: Operations](../../vendors/dolphindb/operations-readme.md)                |
| **Monitoring**               | [DolphinDB: Monitoring](../../vendors/dolphindb/monitoring-readme.md)                |
| **Compliance**               | [DolphinDB: Integration](../../vendors/dolphindb/integration-readme-11.md)           |

**Evidence Pack Mapping**:
[DolphinDB Evidence Pack](../../vendors/dolphindb/poc-planning-evidence-pack.md) aligns with
governance gates documented in [Release Acceptance](release-release-acceptance.md).

______________________________________________________________________

## 📋 Governance Checklist

### For Product Owners

- [ ] Product defined per [Products](products-readme.md) standards
- [ ] Quality gates configured ([Quality](quality-readme.md))
- [ ] SLA baseline established ([SLA](sla-readme.md))
- [ ] Release criteria documented ([Release](release-readme.md))

### For Engineers

- [ ] Quality gates implemented
- [ ] Monitoring configured ([Observability](observability-readme.md))
- [ ] Runbooks created ([Operations](operations-readme.md))
- [ ] Access controls applied ([Access](access-readme.md))

### For SRE

- [ ] SLA monitoring active
- [ ] Incident response procedures ready ([Advanced](advanced-readme-alt.md))
- [ ] Health scores tracked ([Operations](operations-readme.md))
- [ ] Capacity planning done ([Release](release-readme.md))

### For Compliance

- [ ] Audit trails configured ([Audit](audit-readme.md))
- [ ] Compliance standards met ([Compliance](compliance-readme.md))
- [ ] Data masking implemented
- [ ] Retention policies enforced

______________________________________________________________________

## 📊 Statistics

- **Total Documents**: 87 governance documents
- **Categories**: 15 (01-13 + references)
- **Coverage**: Products → Quality → Operations → Compliance → Delivery
- **Integration**: 25+ cross-references to DolphinDB evaluation

**Organization**: ✅ Complete - all governance standards documented and organized

______________________________________________________________________

## 📝 Recent Updates

| Date       | Update                                                      |
| ---------- | ----------------------------------------------------------- |
| 2026-02-20 | Phase 2 complete: All categories organized, workflows added |
| 2026-02-19 | Phase 1: Core standards migrated, executive summary created |
| 2026-02-12 | Governance framework baseline established                   |

______________________________________________________________________

## 🔗 Quick Links

- **[Research Main](../../README.md)** - Complete studies documentation
- **[DolphinDB Evaluation](../../vendors/dolphindb/README.md)** - Vendor-specific docs
- **[Documentation Hub](../../../README.md)** - Normative standards

**Need Help?** Start with the [Executive Summary](executive-summary.md) or use the
[Quick Navigation](#-quick-navigation-by-need) above.

**Navigation**:

- [Executive Summary](executive-summary.md)
- [Data Products Standards](products-readme.md)
- [Quality & Lineage](quality-readme.md)
- [Operations & Runbooks](operations-readme.md)
- [Release Management](release-readme.md)
- [Access & Security](access-readme.md)
- [SLA & Contracts](sla-readme.md)
- [Compliance & Reconciliation](compliance-readme.md)
- [Advanced Topics](advanced-readme.md)
- [Observability & Data Management](observability-readme.md)
- [Advanced Governance](advanced-readme-alt.md)
- [Cost & Workload Management](cost-readme.md)
- [Audit & Compliance](audit-readme.md)
- [Delivery & Enablement](delivery-readme.md)
- [Governance References](references-readme.md)
