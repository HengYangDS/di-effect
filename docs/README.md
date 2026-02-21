# DI+Effect Documentation

**Welcome to the DI+Effect documentation hub.** This guide helps you navigate our comprehensive documentation suite efficiently.

______________________________________________________________________

## 🚀 Quick Start (Choose Your Path)

| Role                       | Start Here                                                       | Time   | Next Steps                                                                                                               |
| -------------------------- | ---------------------------------------------------------------- | ------ | ------------------------------------------------------------------------------------------------------------------------ |
| 🆕 **New Developer**       | [QUICKSTART.md](QUICKSTART.md)                                   | 15 min | [Quick Start Guide](ssot/core/00/01_QUICK_START.md) → [Code Examples](ssot/guides/usage/01_CODE_EXAMPLES.md)             |
| 🏗️ **Technical Architect** | [ARCHITECTURE.md](ARCHITECTURE.md)                               | 20 min | [Layers & DSL](ssot/core/01/01_LAYERS_DSL.md) → [ADR Index](ssot/adr/README.md)                                          |
| 📊 **Product Manager**     | [Project Status](ssot/core/00/00_STATUS.md)                      | 15 min | [Ecosystem Plan](ssot/planning/00/01_ECOSYSTEM_PLAN.md) → [Data Platform](ssot/guides/data-platform/README.md)           |
| 🔧 **SRE / DevOps**        | [Runbook Registry](ssot/guides/reference/05_RUNBOOK_REGISTRY.md) | 10 min | [Operations Guide](ssot/guides/data-platform/07_OPERATIONS/README.md) → [Performance Tuning](ssot/guides/perf/README.md) |
| 🔬 **Researcher**          | [Research Index](research/README.md)                             | 5 min  | [DolphinDB Evaluation](research/vendors/dolphindb/README.md) → [Governance](research/platform/governance/README.md)      |

______________________________________________________________________

## 📚 Documentation Structure

### Two Document Types

#### 📖 SSOT (Single Source of Truth) - Normative Design

**Purpose**: Formal, binding, versioned design decisions and specifications

- **Location**: [`ssot/`](ssot/README.md)
- **Authors**: Architecture Committee
- **Status**: Draft / Accepted / Superseded
- **Usage**: Foundation for code implementation and architecture review
- **Key Sections**:
  - [Core Design](ssot/core/README.md) - Runtime architecture (18 docs)
  - [ADRs](ssot/adr/README.md) - Architecture Decision Records (36 docs)
  - [Guides](ssot/guides/README.md) - Developer guides (74 docs)
  - [Planning](ssot/planning/README.md) - Roadmap and execution (4 docs)

#### 🔬 Research - Exploratory Investigation

**Purpose**: Informal, evaluative, evolving research notes

- **Location**: [`research/`](research/README.md)
- **Authors**: Individual contributors and teams
- **Status**: Active / Archived
- **Usage**: Technology research, POC evaluation, vendor analysis
- **Key Sections**:
  - [DolphinDB Evaluation](research/vendors/dolphindb/README.md) - 128 files in 15 categories
  - [Platform Governance](research/platform/governance/README.md) - 87 files in 14 categories

#### 🔗 Relationship & Promotion Path

```
Research (Exploration) → POC Validation → Evidence Pack → SSOT Proposal → ADR (Binding)
         ↑                                                                   ↓
         └─────────────────────── Feedback & Iteration ──────────────────────┘
```

______________________________________________________________________

## 🗺️ Documentation Map

### Core Documentation (Normative)

| Section              | Files | Purpose                             | Entry Point                                                    |
| -------------------- | ----- | ----------------------------------- | -------------------------------------------------------------- |
| **Core Design**      | 18    | Architecture, types, implementation | [core/README.md](ssot/core/README.md)                          |
| **ADRs**             | 36    | Architecture decisions              | [adr/README.md](ssot/adr/README.md)                            |
| **Reference Guides** | 10    | Cheatsheets, glossary, runbooks     | [reference/README.md](ssot/guides/reference/README.md)         |
| **Usage Guides**     | 3     | Code examples, migration            | [usage/README.md](ssot/guides/usage/README.md)                 |
| **Data Platform**    | 50+   | Data engineering patterns           | [data-platform/README.md](ssot/guides/data-platform/README.md) |
| **Performance**      | 6     | Benchmarks, tuning, monitoring      | [perf/README.md](ssot/guides/perf/README.md)                   |
| **Design**           | 2     | Style guides, organization          | [design/README.md](ssot/guides/design/README.md)               |

### Research Documentation (Exploratory)

| Section        | Files | Purpose                             | Entry Point                                                    |
| -------------- | ----- | ----------------------------------- | -------------------------------------------------------------- |
| **DolphinDB**  | 128   | Vendor evaluation (15 categories)   | [dolphindb/README.md](research/vendors/dolphindb/README.md)    |
| **Governance** | 87    | Platform governance (14 categories) | [governance/README.md](research/platform/governance/README.md) |

______________________________________________________________________

## 🧭 Navigation by Scenario

### I want to...

#### **Add a New Feature**

1. Review related ADRs: [ADR Index](ssot/adr/README.md)
1. Check core types: [Core Types Spec](ssot/core/02/01_CORE_TYPES_SPEC.md)
1. Follow implementation guide: [Implementation Guide](ssot/core/05/01_IMPLEMENTATION_GUIDE.md)
1. Write tests: [Testing Strategy](ssot/guides/reference/04_TESTING_STRATEGY.md)

#### **Debug Performance Issues**

2. Check resource limits: [Resource Limits Tuning](ssot/guides/perf/02_RESOURCE_LIMITS_TUNING.md)
1. Use diagnostics: [Lifecycle Diagnostics](ssot/core/04/02_LIFECYCLE_DIAGNOSTICS.md)
1. Troubleshoot: [Troubleshooting Guide](ssot/guides/perf/06_TROUBLESHOOTING.md)

#### **Write a New ADR**

1. Use template: [ADR Template](ssot/adr/ADR_TEMPLATE.md)
1. Check dependencies: [ADR Dependency Map](ssot/adr/ADR_DEPENDENCY_MAP.md)
1. Follow style guide: [Design Style Guide](ssot/guides/design/01_DESIGN_STYLE_GUIDE.md)
1. Register document: [REGISTRY.md](ssot/REGISTRY.md)

#### **Evaluate a New Technology**

1. Create research doc in: [research/](research/README.md)
1. Follow structure: See existing research documents for reference
1. Prepare evidence pack: [POC Planning](research/vendors/dolphindb/02_poc_planning/README.md)
1. Promote to SSOT: Follow governance workflow

#### **Set Up Development Environment**

1. Quick start: [QUICKSTART.md](QUICKSTART.md)
1. Repo layout: [Repo Layout](ssot/guides/reference/06_REPO_LAYOUT.md)
1. Run checks: [Runbook Registry](ssot/guides/reference/05_RUNBOOK_REGISTRY.md)
1. IDE setup: [IDE Tooling](ssot/guides/reference/10_IDE_TOOLING.md)

______________________________________________________________________

## 🔨 Building Documentation

### Sphinx Site

Build the full documentation site (HTML):

```bash
# Install documentation dependencies
python -m pip install -e "packages/di-effect-core[docs]"

# Build docs (RUN-16)
python -m scripts.run.run_docs
```

Output: `var/artifacts/docs/html/`

**Entry Points**:

- Main index: `docs/index.rst`
- SSOT index: `docs/ssot/index.rst`

### Documentation Checks

Run SSOT validation gates (see [NOTICE.md](ssot/NOTICE.md)):

```bash
# Full policy gate (RUN-01)
python -m scripts.run.run_policy_gate

# Doc-specific checks
# SSOT-01: doc anchors
# SSOT-02: doc naming
# SSOT-03: doc registry
# ... (see ssot/NOTICE.md for full list)
```

______________________________________________________________________

## 📋 Key Documents Index

### Essential Reading

| Document                                                                 | Purpose                    | Time      | Status |
| ------------------------------------------------------------------------ | -------------------------- | --------- | ------ |
| [QUICKSTART.md](QUICKSTART.md)                                           | Environment setup          | 15 min    | ✅     |
| [ARCHITECTURE.md](ARCHITECTURE.md)                                       | System overview            | 20 min    | ✅     |
| [SSOT Index](ssot/README.md)                                             | Design documentation hub   | 10 min    | ✅     |
| [Research Index](research/README.md)                                     | Research documentation hub | 5 min     | ✅     |
| [Quick Reference](ssot/guides/reference/01_QUICK_REFERENCE.md)           | 5-minute API overview      | 5 min     | ✅     |
| [Developer Cheatsheet](ssot/guides/reference/02_DEVELOPER_CHEATSHEET.md) | Common patterns            | 15 min    | ✅     |
| [Glossary](ssot/guides/reference/03_GLOSSARY.md)                         | Terminology reference      | As needed | ✅     |

### Critical References

- **Document Registry**: [REGISTRY.md](ssot/REGISTRY.md) - Canonical document index
- **SSOT Notice**: [NOTICE.md](ssot/NOTICE.md) - SSOT validation tools
- **Runbook Registry**: [05_RUNBOOK_REGISTRY.md](ssot/guides/reference/05_RUNBOOK_REGISTRY.md) - Command reference

______________________________________________________________________

## 📊 Documentation Statistics

- **Total Documents**: 397 markdown/RST files
- **SSOT Documents**: 144 files (core, ADRs, guides, planning)
- **Research Documents**: 249 files (DolphinDB, governance)
- **README Navigation Files**: 47 files
- **Total Directories**: 61 directories
- **Largest Documents**:
  - Implementation Guide: 1875 lines
  - Code Examples: 1790 lines
  - Data Platform Appendix: 1446 lines

______________________________________________________________________

## 🤝 Contributing

### Documentation Guidelines

- **SSOT**: Follow [Design Style Guide](ssot/guides/design/01_DESIGN_STYLE_GUIDE.md)
- **Research**: See existing [research documents](research/README.md) for structure reference
- **ADRs**: Use [ADR Template](ssot/adr/ADR_TEMPLATE.md)
- **All docs**: Register in [REGISTRY.md](ssot/REGISTRY.md)

### Contribution Workflow

1. Check existing docs in [REGISTRY](ssot/REGISTRY.md)
1. Create/update documentation
1. Run validation: `python -m scripts.run.run_policy_gate`
1. Register new docs in [REGISTRY.md](ssot/REGISTRY.md)
1. Update relevant indexes

See main [CONTRIBUTING.md](CONTRIBUTING.md) for full guidelines.

______________________________________________________________________

## 🔗 External Resources

- **Repository**: [GitHub/GitLab URL]
- **Issue Tracker**: [Issues URL]
- **Reference Map**: [guides/data-platform/00_INTRO/02_OVERVIEW.md](ssot/guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao → Fa → Shu → Yong)

**Need Help?**

- 📧 Contact: Architecture Committee
- 💬 Discussion: [Link to discussion forum/slack]
- 🐛 Report doc issues: [Link to issue tracker]
