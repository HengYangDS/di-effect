# DI+Effect Framework - SSOT Design Documentation

- **Status**: Active
- **Last Updated**: 2026-03-17
- **Reference map**: This document
- **Project**: di-effect DI+Effect framework
- **Phase**: Design + implementation complete; release readiness in progress
- **Back**: [DI+Effect Documentation](../README.md)

---

## Migration Notice (2026-03-17)

This SSOT hub includes both:

1. Stable framework design documents.
1. Transitional planning/reference documents from legacy control-plane phases.

For local-first decoupling migration authority, use:

1. [Local-First Decoupling Blueprint README](../operations/blueprint/README.md)
1. [W0 Baseline Freeze And Conflict Matrix](../operations/blueprint/06_W0_BASELINE_FREEZE_CONFLICT_MATRIX.md)

Conflict rule:

1. Framework core design stays governed by SSOT core/ADR.
1. Control-plane migration and legacy-removal interpretation follows the local-first blueprint set.

---

## Quick Start

| Document                                                  | Purpose                  | Read Time |
| --------------------------------------------------------- | ------------------------ | --------- |
| [Quick Reference](guides/reference/01_QUICK_REFERENCE.md) | 5-minute overview        | 5 min     |
| [Project Status](core/00_FRAMEWORK_OVERVIEW.md)                    | Project status overview  | 15 min    |
| [Quick Start Guide](core/00_FRAMEWORK_OVERVIEW.md#00-quick-start)            | API reference + examples | 30 min    |

**Recommended path**: Quick Reference -> Framework Overview -> Explore by section

---

## Key Documents

### Essential References

- **[SSOT Notice](NOTICE.md)** - SSOT context and validation tools
- **[REGISTRY - Document Registry (SSOT)](REGISTRY.md)** - Complete document registry (canonical
  index)
- **[Document Structure](00_STRUCTURE.md)** - Detailed documentation structure and file tree
- **[Reading Guide](00_HOW_TO_READ.md)** - How to navigate and read SSOT documentation

### Section Indexes

- **[Core Design](core/README.md)** - Runtime architecture
- **[ADRs](adr/README.md)** - Architecture Decision Records
- **[Guides](guides/README.md)** - Developer guides
- **[Planning](planning/README.md)** - Roadmap and execution

---

## Documentation Map

### Core Design

**Purpose**: Runtime architecture, types, implementation

| Category           | Documents | Description                                |
| ------------------ | --------- | ------------------------------------------ |
| **Onboarding**     | 5         | Status, audit, quick start, examples/FAQ   |
| **Architecture**   | 2         | Layers/DSL, concurrency/graph              |
| **Type System**    | 2         | Core types, advanced types                 |
| **Implementation** | 6         | Core, DI system, utilities, hooks, testing |
| **Advanced**       | 2         | Compilation cache, lifecycle diagnostics   |
| **Guide**          | 5         | Implementation guide + phase breakdown     |
| **Policy**         | 2         | Optimization strategy, policy engine       |

**Entry**: [Core Documents Index](core/README.md)

### Architecture Decision Records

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
- [Audit Report](adr/reports/ADR_AUDIT_REPORT.md) - Consistency audit

**Template**: [ADR Template: [English Title]](adr/templates/ADR_TEMPLATE.md)

### Guides

**Purpose**: Developer guides and best practices

| Category          | Documents | Description                                      |
| ----------------- | --------- | ------------------------------------------------ |
| **Reference**     | 15        | Cheatsheets, glossary, runbooks, repo layout     |
| **Design**        | 3         | Style guides, documentation organization         |
| **Usage**         | 9         | Code examples, migration, enterprise positioning |
| **FP**            | 2         | Functional programming patterns                  |
| **Performance**   | 8         | Benchmarks, tuning, monitoring                   |
| **Data Platform** | 51        | Data engineering patterns and POCs               |

**Entry**: [Guides Index](guides/README.md)

### Planning

**Purpose**: Roadmap and execution tracking

- Ecosystem plan
- SSOT alignment checklist
- Closed-loop checklist
- Full picture progress

**Entry**: [Planning Directory](planning/README.md)

---

## Navigation by Role

### New Developer

1. [Quick Reference](guides/reference/01_QUICK_REFERENCE.md) (5 min)
1. [Quick Start](core/00_FRAMEWORK_OVERVIEW.md#00-quick-start) (30 min)
1. [Code Examples](guides/usage/01_CODE_EXAMPLES.md) (browse)
1. [Developer Cheatsheet](guides/reference/02_DEVELOPER_CHEATSHEET.md) (reference)

### Technical Architect

1. [Project Status](core/00_FRAMEWORK_OVERVIEW.md) (15 min)
1. [Layers & DSL](core/01_ARCHITECTURE_LAYERS.md) (40 min)
1. [ADR Index](adr/README.md) (browse)
1. [Data Platform Overview](guides/data-platform/README.md#data-platform---overview) (30 min)

### Data Engineer

1. [Data Platform Fast Read](guides/data-platform/README.md#data-platform---fast-read) (10 min)
1. [DSL Contract](guides/data-platform/01_DSL.md) (20 min)
1. [Connectors Guide](guides/data-platform/04_CONNECTORS.md) (browse)
1. [Operations Runbook](guides/data-platform/07_OPERATIONS.md) (reference)

### SRE / DevOps

1. [Runbook Registry](guides/reference/05_RUNBOOK_REGISTRY.md) (reference)
1. [Operations Guide](guides/data-platform/07_OPERATIONS.md) (browse)
1. [Performance Tuning](guides/perf/README.md) (browse)
1. [Lifecycle Diagnostics](core/04_LIFECYCLE_AND_DIAGNOSTICS.md) (reference)

---

## Documentation Statistics

- **Canonical inventory**: [REGISTRY - Document Registry (SSOT)](REGISTRY.md)
- **Line counts**: `python -m scripts.sync.update_design_doc_counts`
- **Freshness**: `python -m scripts.checks.check_doc_freshness --all`

---

## Maintenance

### Autonomous Workflow

- Run RUN-53: Apply unattended maintenance and policy checks
- Run RUN-54: Summarize and gate assumption defaults
- See [Autonomous Execution](guides/reference/09_AUTONOMOUS_EXECUTION.md) for protocol

### Validation Gates

All SSOT validation tools are documented in [SSOT Notice](NOTICE.md):

- SSOT-01: doc anchors
- SSOT-02: doc naming
- SSOT-03: doc registry
- ... (see NOTICE for full list)

Run full policy gate: `python -m scripts.run.run_policy` (RUN-01)

### Document Registration

All new documents must be registered in [REGISTRY - Document Registry (SSOT)](REGISTRY.md) before
linking elsewhere. See
[SSOT Notice](NOTICE.md) for governance rules.

---

## Related Documentation

- **Documentation Hub**: See [DI+Effect Documentation](../README.md) for overall documentation hub
- **Research Documentation**: See [Research Documentation](../research/README.md) for exploratory
  findings
- **QUICKSTART**: See [Quick Start](../README.md) for environment setup
- **ARCHITECTURE**: See [Architecture](core/01_ARCHITECTURE_LAYERS.md) for system overview

---

## Recent Updates

| Date       | Update                                                                       |
| ---------- | ---------------------------------------------------------------------------- |
| 2026-02-25 | Add format selection guide with decision tree and migration checklist        |
| 2026-02-20 | Restructure SSOT README for clarity; update structure and reading references |
| 2026-02-19 | Update resource limits and metrics documentation                             |
| 2026-02-14 | Add ADR-036 (Resource Limits Placement)                                      |
| 2026-02-13 | Update MapBackend ADR to v1.4                                                |

- **For document structure**, see [Guide Organization](guides/design/02_GUIDE_ORGANIZATION.md).
- **For reading guidance**, see [Quick Reference](guides/reference/01_QUICK_REFERENCE.md).
