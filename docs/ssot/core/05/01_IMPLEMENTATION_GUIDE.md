# 05 - Implementation Guide

- **Version**: 7.0 (Refactored for clarity)
- **Last Updated**: 2026-02-20
- **Status**: Active
- **Reference map**: [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao → Fa → Shu → Yong)

______________________________________________________________________

## Overview

This guide provides a **phased implementation roadmap** for the DI+Effect framework, breaking down 65-71 days of effort into four manageable phases.

**Total Effort Estimate**:

- Code implementation: 38 days
- Documentation work: 27-33 days
- **Total**: 65-71 days

______________________________________________________________________

## Implementation Principles

### Progressive Delivery

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  P1["Phase 1<br/>MVP"] --> P2["Phase 2<br/>Core"]
  P2 --> P3["Phase 3<br/>Adv"]
  P3 --> P4["Phase 4<br/>Prod"]
  classDef phase fill:#e8eaf6,stroke:#5c6bc0,stroke-width:2px,color:#212121
  class P1,P2,P3,P4 phase
```

**Key Principles**:

1. **Incremental Delivery**: Each phase produces working functionality
1. **Test-First**: TDD with ≥95% line coverage, ≥90% branch coverage
1. **Documentation Alignment**: Update docs after each phase

**Risk Mitigation**: Phased approach enables early validation and course correction.

______________________________________________________________________

## Phase Roadmap

| Phase       | Duration | Focus                     | Document                                                 |
| ----------- | -------- | ------------------------- | -------------------------------------------------------- |
| **Phase 1** | 10 days  | MVP - Basic DI            | [02_PHASE1_MVP.md](02_PHASE1_MVP.md)                     |
| **Phase 2** | 15 days  | Core Features - DI+Effect | [03_PHASE2_CORE_FEATURES.md](03_PHASE2_CORE_FEATURES.md) |
| **Phase 3** | 8 days   | Advanced Features         | [04_PHASE3_ADVANCED.md](04_PHASE3_ADVANCED.md)           |
| **Phase 4** | 5 days   | Production Ready          | [05_PHASE4_PRODUCTION.md](05_PHASE4_PRODUCTION.md)       |

**Total**: 38 days code implementation

**Navigation**:

- [02_PHASE1_MVP](02_PHASE1_MVP.md)
- [03_PHASE2_CORE_FEATURES](03_PHASE2_CORE_FEATURES.md)
- [04_PHASE3_ADVANCED](04_PHASE3_ADVANCED.md)
- [05_PHASE4_PRODUCTION](05_PHASE4_PRODUCTION.md)

______________________________________________________________________

## Quick Navigation

### By Goal

**"I want to start implementation"**:
→ Begin with [Phase 1: MVP](02_PHASE1_MVP.md) (Basic DI container)

**"I need to understand the architecture"**:
→ Read [Phase 2: Core Features](03_PHASE2_CORE_FEATURES.md) (Five-Layer Architecture)

**"I need optimization guidance"**:
→ See [Phase 3: Advanced Features](04_PHASE3_ADVANCED.md) (Compilation cache, diagnostics)

**"I need production checklist"**:
→ Check [Phase 4: Production Ready](05_PHASE4_PRODUCTION.md) (Observability, resilience)

### By Role

**New Implementer**:

- Start: Phase 1 scope + implementation tasks
- Time: 2 hours to understand, 10 days to implement

**Technical Lead**:

- Review: All phase scopes + deliverables
- Time: 1 hour overview, reference as needed

**Architect**:

- Focus: Phase 2 (architecture) + Phase 3 (optimization)
- Time: 3 hours deep dive

______________________________________________________________________

## Coverage Standards

All phases must meet these quality gates (per `guidelines.md` Section 3.3):

| Metric                    | Target | Description                    |
| ------------------------- | ------ | ------------------------------ |
| **Line Coverage**         | ≥95%   | Business logic must be covered |
| **Branch Coverage**       | ≥90%   | All if/else paths tested       |
| **Mutation Score**        | ≥80%   | Tests catch real bugs          |
| **Cyclomatic Complexity** | ≤10    | Keep functions simple          |

**Validation**: Run `RUN-10` (test gate) after each phase.

______________________________________________________________________

## Milestone Checkpoints

### Phase 1 Complete (Day 10)

- ✅ Basic DI container working
- ✅ Singleton + factory resolution
- ✅ Tests: 95% line, 90% branch
- ✅ Documentation: Core API docstrings

### Phase 2 Complete (Day 25)

- ✅ Five-layer architecture implemented
- ✅ Effect composition working
- ✅ Concurrency support complete
- ✅ Documentation: Architecture guide

### Phase 3 Complete (Day 33)

- ✅ Compilation cache optimized
- ✅ Lifecycle diagnostics enabled
- ✅ Advanced types supported
- ✅ Documentation: Optimization guide

### Phase 4 Complete (Day 38)

- ✅ Observability hooks integrated
- ✅ Resilience patterns tested
- ✅ Production runbooks written
- ✅ Documentation: Operations guide

**Final Validation**: All 24 SSOT policy checks passing (`RUN-01`).

______________________________________________________________________

## Related Documents

### Core Design

- [Layers & DSL](../01/01_LAYERS_DSL.md) - Five-layer architecture overview
- [Core Types](../02/01_CORE_TYPES_SPEC.md) - Type system specification
- [DI System](../03/02_DI_SYSTEM.md) - Dependency injection deep dive

### ADRs

- [ADR-001: Immutability](../../adr/ADR-001-IMMUTABILITY.md)
- [ADR-002: Five-Layer Architecture](../../adr/ADR-002-EFFECT_FIVE_LAYER.md)
- [ADR-013: Compilation & Caching](../../adr/ADR-013-PROGRESSIVE_COMPILATION.md)

### Guides

- [Developer Cheatsheet](../../guides/reference/02_DEVELOPER_CHEATSHEET.md)
- [Testing Strategy](../03/05_TESTING.md)
- [Code Examples](../../guides/usage/01_CODE_EXAMPLES.md)

______________________________________________________________________

## Document History

- **v7.0** (2026-02-20): Refactored into modular phase documents for clarity
- **v6.3** (2026-02-20): Consolidated from 35 ADR decisions
- **v6.0** (2026-02-18): Added extension contracts and Phase 4 details
