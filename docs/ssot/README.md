# DI+Effect Framework - SSOT Design Documentation

- **Project**: di-effect-core DI+Effect framework
- **Phase**: Design + implementation complete; release readiness in progress
- **Last Updated**: 2026-02-20
- **Status**: Active
- **Reference map**: [guides/data-platform/00_INTRO/02_OVERVIEW.md](guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao → Fa → Shu → Yong)

______________________________________________________________________

## 🚀 Quick Start

| Document                                                  | Purpose                  | Read Time |
| --------------------------------------------------------- | ------------------------ | --------- |
| [Quick Reference](guides/reference/01_QUICK_REFERENCE.md) | 5-minute overview        | 5 min     |
| [Project Status](core/00/00_STATUS.md)                    | Project status overview  | 15 min    |
| [Quick Start Guide](core/00/01_QUICK_START.md)            | API reference + examples | 30 min    |

**Recommended path**: Quick Reference → Status → Quick Start Guide → Explore by section

______________________________________________________________________

## 📚 Key Documents

### Essential References

- **[NOTICE.md](NOTICE.md)** - SSOT context and validation tools
- **[REGISTRY.md](REGISTRY.md)** - Complete document registry (canonical index)
- **[Document Structure](00_STRUCTURE.md)** - Detailed documentation structure and file tree
- **[Reading Guide](00_HOW_TO_READ.md)** - How to navigate and read SSOT documentation

### Section Indexes

- **[Core Design](core/README.md)** - Runtime architecture (18 docs)
- **[ADRs](adr/README.md)** - Architecture Decision Records (36 docs)
- **[Guides](guides/README.md)** - Developer guides (74 docs)
- **[Planning](planning/README.md)** - Roadmap and execution (4 docs)

______________________________________________________________________

## 🗺️ Documentation Map

### Core Design (18 documents)

**Purpose**: Runtime architecture, types, implementation

| Category           | Documents | Description                                |
| ------------------ | --------- | ------------------------------------------ |
| **Onboarding**     | 3         | Status, quick start, examples/FAQ          |
| **Architecture**   | 2         | Layers/DSL, concurrency/graph              |
| **Type System**    | 2         | Core types, advanced types                 |
| **Implementation** | 5         | Core, DI system, utilities, hooks, testing |
| **Advanced**       | 2         | Compilation cache, lifecycle diagnostics   |
| **Guide**          | 1         | Implementation guide (comprehensive)       |
| **Policy**         | 2         | Optimization strategy, policy engine       |

**Entry**: [core/README.md](core/README.md)

### Architecture Decision Records (36 documents)

**Purpose**: Formal architecture decisions

Key ADRs:

- ADR-001: Immutability principle
- ADR-002: Effect five-layer architecture
- ADR-023: Result type definition
- ADR-029: MapBackend strategy
- ADR-036: Resource limits placement

**Indexes**:

- [ADR README](adr/README.md) - Reading guide
- [ADR Index](adr/ADR_INDEX.md) - Reading order
- [Dependency Map](adr/ADR_DEPENDENCY_MAP.md) - ADR dependencies
- [Audit Report](adr/ADR_AUDIT_REPORT.md) - Consistency audit

**Template**: [ADR_TEMPLATE.md](adr/ADR_TEMPLATE.md)

### Guides (74 documents)

**Purpose**: Developer guides and best practices

| Category          | Documents | Description                                      |
| ----------------- | --------- | ------------------------------------------------ |
| **Reference**     | 10        | Cheatsheets, glossary, runbooks, repo layout     |
| **Design**        | 2         | Style guides, documentation organization         |
| **Usage**         | 3         | Code examples, migration, enterprise positioning |
| **FP**            | 1         | Functional programming patterns                  |
| **Performance**   | 6         | Benchmarks, tuning, monitoring                   |
| **Data Platform** | 50+       | Data engineering patterns and POCs               |

**Entry**: [guides/README.md](guides/README.md)

### Planning (4 documents)

**Purpose**: Roadmap and execution tracking

- Ecosystem plan
- SSOT alignment checklist
- Closed-loop checklist
- Full picture progress

**Entry**: [planning/README.md](planning/README.md)

______________________________________________________________________

## 🧭 Navigation by Role

### New Developer

1. [Quick Reference](guides/reference/01_QUICK_REFERENCE.md) (5 min)
1. [Quick Start](core/00/01_QUICK_START.md) (30 min)
1. [Code Examples](guides/usage/01_CODE_EXAMPLES.md) (browse)
1. [Developer Cheatsheet](guides/reference/02_DEVELOPER_CHEATSHEET.md) (reference)

### Technical Architect

1. [Project Status](core/00/00_STATUS.md) (15 min)
1. [Layers & DSL](core/01/01_LAYERS_DSL.md) (40 min)
1. [ADR Index](adr/README.md) (browse)
1. [Data Platform Overview](guides/data-platform/00_INTRO/02_OVERVIEW.md) (30 min)

### Data Engineer

1. [Data Platform Fast Read](guides/data-platform/00_INTRO/01_FAST_READ.md) (10 min)
1. [DSL Contract](guides/data-platform/01_DSL.md) (20 min)
1. [Connectors Guide](guides/data-platform/04_CONNECTORS/README.md) (browse)
1. [Operations Runbook](guides/data-platform/07_OPERATIONS/README.md) (reference)

### SRE / DevOps

1. [Runbook Registry](guides/reference/05_RUNBOOK_REGISTRY.md) (reference)
1. [Operations Guide](guides/data-platform/07_OPERATIONS/README.md) (browse)
1. [Performance Tuning](guides/perf/README.md) (browse)
1. [Lifecycle Diagnostics](core/04/02_LIFECYCLE_DIAGNOSTICS.md) (reference)

______________________________________________________________________

## 📊 Documentation Statistics

- **Total Documents**: 144 markdown files
- **Core Design**: 18 documents (architecture, types, implementation)
- **ADRs**: 36 documents (formal decisions)
- **Guides**: 74 documents (usage, performance, data platform)
- **Planning**: 4 documents (roadmap, progress tracking)
- **README Indexes**: 12 navigation files

**Largest Documents**:

- Implementation Guide: 1875 lines
- Code Examples: 1790 lines
- Data Platform Appendix: 1446 lines
- DI System: 1025 lines

______________________________________________________________________

## 🔨 Maintenance

### Autonomous Workflow

- Run RUN-53: Apply unattended maintenance and policy checks
- Run RUN-54: Summarize and gate assumption defaults
- See [Autonomous Execution](guides/reference/09_AUTONOMOUS_EXECUTION.md) for protocol

### Validation Gates

All SSOT validation tools are documented in [NOTICE.md](NOTICE.md):

- SSOT-01: doc anchors
- SSOT-02: doc naming
- SSOT-03: doc registry
- ... (24 gates total)

Run full policy gate: `python -m scripts.run.run_policy_gate` (RUN-01)

### Document Registration

All new documents must be registered in [REGISTRY.md](REGISTRY.md) before linking elsewhere. See [NOTICE.md](NOTICE.md) for governance rules.

______________________________________________________________________

## 🔗 Related Documentation

- **Repository Root**: See [../README.md](../README.md) for overall documentation hub
- **Research Documentation**: See [../research/README.md](../research/README.md) for exploratory findings
- **QUICKSTART**: See [../QUICKSTART.md](../QUICKSTART.md) for environment setup
- **ARCHITECTURE**: See [../ARCHITECTURE.md](../ARCHITECTURE.md) for system overview

______________________________________________________________________

## 📝 Recent Updates

| Date       | Update                                                                       |
| ---------- | ---------------------------------------------------------------------------- |
| 2026-02-20 | Restructure SSOT README for clarity; update structure and reading references |
| 2026-02-19 | Update resource limits and metrics documentation                             |
| 2026-02-14 | Add ADR-036 (Resource Limits Placement)                                      |
| 2026-02-13 | Update MapBackend ADR to v1.4                                                |

**For detailed document structure**, see [guides/design/02_GUIDE_ORGANIZATION.md](guides/design/02_GUIDE_ORGANIZATION.md)
**For reading guidance**, see [guides/reference/01_QUICK_REFERENCE.md](guides/reference/01_QUICK_REFERENCE.md)
