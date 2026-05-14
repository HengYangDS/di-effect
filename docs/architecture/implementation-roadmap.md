---
Status: stable
Date: 2026-05-14
---

# Implementation Roadmap and Optimization

- **Last Updated**: 2026-05-14
- **Status**: Active
- **Reference map**: [Core Documents Index](README.md)

Historical phased implementation plan, optimization strategy, and policy engine reading map.

## Implementation Guide

- **Version**: 8.0 (current-state boundary repair)

---

## Overview

This guide preserves the original phased implementation roadmap as design provenance. The core
framework packages now exist under [`packages/`](../../packages/), so the phase estimates below are
not a current delivery schedule and must not be read as proof that implementation has not started.

Use this document for three things:

- understanding the intended build order behind the current modules;
- finding deeper optimization, observability, type-system, and policy-engine notes;
- checking whether a proposed change preserves the architecture that the phase documents describe.

For current truth, prefer package sources, package READMEs, ADRs, DECs, OpenSpec specs, and command
outputs. Planning status lives under [Planning Directory](../planning/README.md); release status
lives under [Release Hub](../operations/release/README.md).

---

## Implementation Principles

### Progressive Delivery

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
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
1. **Documentation Alignment**: Update docs with implementation evidence

**Risk Mitigation**: Phased delivery remains a useful reasoning model for new work, but current
changes should be planned through OpenSpec and validated against the live package graph.

---

## Historical Phase Roadmap

| Phase       | Duration | Focus                     | Document                                                                                                                 |
| ----------- | -------- | ------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| **Phase 1** | 10 days  | MVP - Basic DI            | [Phase 1: MVP Implementation - 10 Days](implementation-roadmap/phase-1-mvp-implementation.md)                            |
| **Phase 2** | 15 days  | Core Features - DI+Effect | [Phase 2: Core Features Implementation - 15 Days](implementation-roadmap/phase-2-core-features-implementation.md)        |
| **Phase 3** | 8 days   | Advanced Features         | [Phase 3: Advanced Features Implementation - 8 Days](implementation-roadmap/phase-3-advanced-features-implementation.md) |
| **Phase 4** | 5 days   | Production Ready          | [Phase 4: Production Ready Implementation - 5 Days](implementation-roadmap/phase-4-production-ready-implementation.md)   |

The durations are retained as historical sizing notes only.

**Navigation**:

- [Phase 1: MVP Implementation - 10 Days][ref-1]
- [Phase 2: Core Features Implementation - 15 Days][ref-2]
- [Phase 3: Advanced Features Implementation - 8 Days][ref-3]
- [Phase 4: Production Ready Implementation - 5 Days][ref-4]

---

## Quick Navigation

### By Goal

**"I need to change current implementation"**: → Start from the relevant package source and package
README, then use the phase document as background.

**"I need to understand the architecture"**: → Read
[Phase 2: Core Features](implementation-roadmap/phase-2-core-features-implementation.md) (Five-Layer
Architecture)

**"I need optimization guidance"**: → See [Phase 3: Advanced Features][ref-5] (Compilation cache,
diagnostics)

**"I need production checklist"**: → Check [Phase 4: Production Ready][ref-6] (Observability,
resilience)

### By Role

**New Implementer**:

- Start: current package README + relevant architecture entry
- Use phase docs to understand historical build order and expected invariants

**Technical Lead**:

- Review: All phase scopes + deliverables
- Confirm proposed changes against ADRs, package boundaries, and command-plane gates

**Architect**:

- Focus: Phase 2 (architecture) + Phase 3 (optimization)
- Use phase docs as provenance, not as current project status

---

## Coverage Standards

Architecture work should preserve the historical quality targets and the current repository gates.
The targets below describe intended coverage posture rather than a live status report
([Guidelines: Context + Rationale (Docs Mirror)][ref-7]):

| Metric                    | Target | Description                    |
| ------------------------- | ------ | ------------------------------ |
| **Line Coverage**         | ≥95%   | Business logic must be covered |
| **Branch Coverage**       | ≥90%   | All if/else paths tested       |
| **Mutation Score**        | ≥80%   | Tests catch real bugs          |
| **Cyclomatic Complexity** | ≤10    | Keep functions simple          |

**Validation**: use current command-plane entries from
[Runbook Registry](../guides/reference/runbook-registry.md). For architecture-only edits, run:

```sh
./di-effect docs check fast docs/architecture
./di-effect repo check governance agent-directives
```

---

## Historical Milestone Checkpoints

These checkpoints explain the original delivery intent. They are not live completion assertions.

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

**Final Validation**: current SSOT and governance validation lives in
[Runbook Registry](../guides/reference/runbook-registry.md) and command-plane output.

---

## Related Documents

### Core Design

- [Layers & DSL](architecture-layers.md) - Five-layer architecture overview
- [Core Types](type-system.md) - Type system specification
- [DI System](implementation-reference/dependency-injection-system-implementation.md) - Dependency
  injection deep dive

### ADRs

- [ADR-001: Immutability](../adr/accepted/adr-001-immutability.md)
- [ADR-002: Five-Layer Architecture](../adr/accepted/adr-002-effect-five-layer.md)
- [ADR-013: Compilation & Caching](../adr/accepted/adr-013-progressive-compilation.md)

### Guides

- [Developer Cheatsheet](../guides/reference/developer-cheatsheet.md)
- [Testing Strategy](implementation-reference/testing-and-acceptance-standards.md)
- [Code Examples](../guides/usage/code-examples.md)

---

## Document History

- **v8.0** (2026-05-14): Reframed phase material as historical provenance and current guidance map
- **v7.0** (2026-02-20): Refactored into modular phase documents for clarity
- **v6.3** (2026-02-20): Consolidated from 35 ADR decisions
- **v6.0** (2026-02-18): Added extension contracts and Phase 4 details

---

## Section Index

- [Phase 1: MVP Implementation](implementation-roadmap/phase-1-mvp-implementation.md)
- [Phase 2: Core Features][ref-10]
- [Phase 3: Advanced Features][ref-11]
- [Phase 4: Production Ready][ref-12]
- [Observability Implementation Guide][ref-13]
- [Type System Implementation Guide][ref-14]
- [Unified Optimization Strategy][ref-15]
- [Policy Engine](implementation-roadmap/policy-engine.md)

[ref-1]: implementation-roadmap/phase-1-mvp-implementation.md
[ref-10]: implementation-roadmap/phase-2-core-features-implementation.md
[ref-11]: implementation-roadmap/phase-3-advanced-features-implementation.md
[ref-12]: implementation-roadmap/phase-4-production-ready-implementation.md
[ref-13]: implementation-roadmap/observability-implementation-guide.md
[ref-14]: implementation-roadmap/type-system-implementation-guide.md
[ref-15]: implementation-roadmap/unified-optimization-strategy.md
[ref-2]: implementation-roadmap/phase-2-core-features-implementation.md
[ref-3]: implementation-roadmap/phase-3-advanced-features-implementation.md
[ref-4]: implementation-roadmap/phase-4-production-ready-implementation.md
[ref-5]: implementation-roadmap/phase-3-advanced-features-implementation.md
[ref-6]: implementation-roadmap/phase-4-production-ready-implementation.md
[ref-7]: ../../rules/guidelines/context_rationale.md#quality
