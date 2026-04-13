# Architecture Decision Records (ADR)

- **Last Updated**: 2026-03-22
- **Scope**: ADR index and reading guide
- **Status**: Active
- **Reference map**: [ADR Index](adr-index.md)

Core framework design decisions under [`accepted/`](accepted/) (`accepted/ADR-NNN-*.md`).
These cover immutability, layer boundaries, DI system, type system, concurrency, and other
foundational architecture choices. Large ADRs may include a same-named section folder for
appendices; the primary file stays the entry point.

Tooling and process decisions live in a separate directory: [`docs/dec/`](../dec/README.md).

Superseded records are kept under [`archive/`](archive/) and are not part of the default reading
order.
ADR audit materials and supporting analysis live under [`reports/`](reports/).

______________________________________________________________________

## Index

### Core, must-read

| ADR                                                        | Title                                    | Topic                | Status   |
| ---------------------------------------------------------- | ---------------------------------------- | -------------------- | -------- |
| [ADR-001](accepted/adr-001-immutability.md)                | Core Data Structure Immutability         | Core data structures | Accepted |
| [ADR-002](accepted/adr-002-effect-five-layer.md)           | Five-Layer Effect Architecture           | Core architecture    | Accepted |
| [ADR-004](accepted/adr-004-di-run-return.md)               | Injector.run Return Semantics            | Dependency injection | Accepted |
| [ADR-005](accepted/adr-005-scope-abstraction.md)           | Scope Lifecycle Abstraction              | Lifecycle            | Accepted |
| [ADR-009](accepted/adr-009-type-variable-management.md)    | Type Variable Management                 | Type system          | Accepted |
| [ADR-023](accepted/adr-023-result-type-definition.md)      | Result Type Definition                   | Type system          | Accepted |
| [ADR-028](accepted/adr-028-error-channel-policy.md)        | Exception vs Result Error Channel Policy | Error boundary       | Accepted |
| [ADR-029](accepted/adr-029-mapbackend-strategy.md)         | MapBackend Strategy and Diagnostics      | Core backends        | Accepted |
| [ADR-030](accepted/adr-030-dependency-key-policy.md)       | Dependency Key Identity Policy           | Dependency identity  | Accepted |
| [ADR-032](accepted/adr-032-compatibility-base-boundary.md) | Compatibility Package Boundary           | Compatibility        | Accepted |
| [ADR-033](accepted/adr-033-dependency-cycle-policy.md)     | Dependency Cycle Policy                  | Dependency graph     | Accepted |

### Recommended

| ADR                                                             | Title                                        | Topic                 | Status   |
| --------------------------------------------------------------- | -------------------------------------------- | --------------------- | -------- |
| [ADR-003](accepted/adr-003-effect-standardization.md)           | Core Effect Type Standardization             | Type system           | Accepted |
| [ADR-006](accepted/adr-006-constructor-injection.md)            | Constructor Injection Strategy               | Dependency injection  | Accepted |
| [ADR-031](accepted/adr-031-field-capability-absorption.md)      | No-Facade Field Capability Absorption        | Capability absorption | Accepted |
| [ADR-007](accepted/adr-007-exceptions-implementation.md)        | Framework Exceptions Taxonomy                | Error system          | Accepted |
| [ADR-008](accepted/adr-008-backports-integration.md)            | Backports Integration                        | Compatibility         | Accepted |
| [ADR-010](accepted/adr-010-async-processing.md)                 | Async Injector Architecture                  | Concurrency           | Accepted |
| [ADR-011](accepted/adr-011-observability-strategy.md)           | Observability Strategy                       | Observability         | Accepted |
| [ADR-012](accepted/adr-012-thread-safety.md)                    | Thread Safety Strategy                       | Concurrency           | Accepted |
| [ADR-013](accepted/adr-013-progressive-compilation.md)          | Progressive Execution Plan Compilation       | Performance           | Accepted |
| [ADR-020](accepted/adr-020-enterprise-architecture.md)          | Enterprise Architecture and Ecosystem Layout | Ecosystem planning    | Accepted |
| [ADR-025](accepted/adr-025-optional-dependencies.md)            | Optional Dependency Resolution Policy        | Dependency management | Accepted |
| [ADR-027](accepted/adr-027-hook-contracts.md)                   | Hook Contracts and Event Taxonomy            | Observability         | Accepted |
| [ADR-034](accepted/adr-034-pipeline-dsl-specification.md)       | Pipeline DSL Extension Contract              | Pipeline DSL          | Accepted |
| [ADR-037](accepted/adr-037-ir-foundation-and-audit-envelope.md) | Unified IR Foundation and Audit Envelope     | IR + governance       | Accepted |

### Extensions and optional

| ADR                                                           | Title                                                 | Topic                  | Status     |
| ------------------------------------------------------------- | ----------------------------------------------------- | ---------------------- | ---------- |
| [ADR-014](accepted/adr-014-parallel-resolution.md)            | Synchronous Parallel Dependency Resolution            | Concurrency            | Accepted   |
| [ADR-015](accepted/adr-015-opentelemetry.md)                  | Optional OpenTelemetry Integration                    | Observability          | Accepted   |
| [ADR-016](accepted/adr-016-global-cache.md)                   | Cross-Injector Global Cache Strategy                  | Performance            | Accepted   |
| [ADR-017](accepted/adr-017-hkt-simulation.md)                 | Higher-Kinded Types Simulation                        | Type system            | Accepted   |
| [ADR-018](accepted/adr-018-graph-persistence.md)              | Dependency Graph Export Format                        | Tooling                | Accepted   |
| [ADR-019](archive/adr-019-visualization.md)                   | Dependency Graph Visualization                        | Tooling                | Superseded |
| [ADR-021](accepted/adr-021-config-dsl-syntax-sugar.md)        | Configuration Adapter and Syntax Sugar Specification  | Developer experience   | Accepted   |
| [ADR-022](accepted/adr-022-operator-overloading.md)           | Operator Overloading and Algebraic Laws Specification | API syntax             | Accepted   |
| [ADR-024](accepted/adr-024-result-extensions.md)              | Optional Result Combinator Extensions                 | API ergonomics         | Accepted   |
| [ADR-026](accepted/adr-026-serialization-strategy.md)         | Serde Serialization Strategy                          | Serialization          | Accepted   |
| [ADR-035](accepted/adr-035-orchestration-adapter-contract.md) | Orchestration Adapter Contract                        | Orchestration adapters | Accepted   |

______________________________________________________________________

## How to Read

### By priority

Core -> Recommended -> Extensions and optional to build the overall understanding.

### By topic

- **Core architecture**: [ADR-001](accepted/adr-001-immutability.md) ->
  [ADR-029](accepted/adr-029-mapbackend-strategy.md) ->
  [ADR-002](accepted/adr-002-effect-five-layer.md) ->
  [ADR-003](accepted/adr-003-effect-standardization.md)
- **Dependency injection**: [ADR-005](accepted/adr-005-scope-abstraction.md) ->
  [ADR-006](accepted/adr-006-constructor-injection.md) ->
  [ADR-004](accepted/adr-004-di-run-return.md)
- **Dependency identity and cycles**: [ADR-030](accepted/adr-030-dependency-key-policy.md) ->
  [ADR-033](accepted/adr-033-dependency-cycle-policy.md)
- **Field capability absorption**:
  [ADR-031](accepted/adr-031-field-capability-absorption.md) ->
  [ADR-005](accepted/adr-005-scope-abstraction.md) ->
  [ADR-006](accepted/adr-006-constructor-injection.md)
- **Dependency management**: [ADR-025](accepted/adr-025-optional-dependencies.md) ->
  [ADR-008](accepted/adr-008-backports-integration.md)
- **Error handling**: [ADR-028](accepted/adr-028-error-channel-policy.md) ->
  [ADR-023](accepted/adr-023-result-type-definition.md) ->
  [ADR-024](accepted/adr-024-result-extensions.md) ->
  [ADR-007](accepted/adr-007-exceptions-implementation.md) ->
  [ADR-004](accepted/adr-004-di-run-return.md)
- **Concurrency and performance**:
  [ADR-010](accepted/adr-010-async-processing.md) ->
  [ADR-012](accepted/adr-012-thread-safety.md) ->
  [ADR-013](accepted/adr-013-progressive-compilation.md) ->
  [ADR-014](accepted/adr-014-parallel-resolution.md)

**Continued**:

- **Observability**: [ADR-027](accepted/adr-027-hook-contracts.md) ->
  [ADR-011](accepted/adr-011-observability-strategy.md) ->
  [ADR-015](accepted/adr-015-opentelemetry.md)
- **Compatibility boundary**: [ADR-032](accepted/adr-032-compatibility-base-boundary.md) ->
  [ADR-008](accepted/adr-008-backports-integration.md) ->
  [ADR-029](accepted/adr-029-mapbackend-strategy.md)
- **Serialization**: [ADR-026](accepted/adr-026-serialization-strategy.md) ->
  [ADR-025](accepted/adr-025-optional-dependencies.md) ->
  [ADR-023](accepted/adr-023-result-type-definition.md)
- **Pipeline and orchestration**: [ADR-034](accepted/adr-034-pipeline-dsl-specification.md) ->
  [ADR-035](accepted/adr-035-orchestration-adapter-contract.md) ->
  [ADR-020](accepted/adr-020-enterprise-architecture.md)

______________________________________________________________________

## ADR Format

ADRs must follow the unified structure (see [ADR Template: [English Title]](templates/adr-template.md)):

```markdown
# ADR-XXX: Title

- **Decision Makers**: ...
- **Priority**: ...
- **Status**: Draft / Accepted / Superseded
- **Decision Date**: YYYY-MM-DD
- **Updated**: 2026-03-01
- **Latest Version**: X.Y
- **Scope**: [System] / [Core | Module | Global] / [Subsystem]
- **Constraints**: See [Constraints](#constraints)

---

## Background
---
## Problem Statement
---
## Constraints
---
## Decision
---
## Impact Assessment
---
## Alternatives
---
## References
---
## Version History
```

______________________________________________________________________

## ADR Author Checklist

- [ ] Update [`adr-code-links.md`](adr-code-links.md) with ADR-to-code and code-to-ADR entries.
- [ ] Run `python -m scripts.checks.check_adr_code_links`.

______________________________________________________________________

## Supporting ADR Artifacts

- [ADR Index (di-effect-core)](adr-index.md) - ADR reading order SSOT
- [ADR: Dependency Map - di-effect-core](adr-dependency-map.md) - ADR dependency map
- [ADR Code Link Registry](adr-code-links.md) - ADR/code bidirectional link registry
- [ADR: Audit Report - di-effect-core End State](reports/adr-audit-report.md) - ADR audit report and
  SSOT alignment review

______________________________________________________________________

## Related Documents

### Active documents

- [Implementation Roadmap](../architecture/implementation-roadmap.md)
- [Design Style Guide](../guides/design/design-style-guide.md)
- [Framework Overview](../architecture/framework-overview.md)
- [Type System](../architecture/type-system.md)
- [Implementation Reference](../architecture/implementation-reference.md)

______________________________________________________________________

## Version History

| Version | Date       | Change                                                            |
| ------- | ---------- | ----------------------------------------------------------------- |
| 3.4     | 2026-02-28 | Require ADR/code link registry updates for new ADRs               |
| 3.3     | 2026-02-28 | Add ADR/code bidirectional link registry                          |
| 3.2     | 2026-01-27 | Promote ADR-034/035 to Accepted (implementation gates defined)    |
| 3.1     | 2026-01-26 | Add ADR-034/035 for pipeline and orchestration contracts          |
| 3.0     | 2026-01-26 | Add ADR-027/028/029, promote ADR-020/024, mark ADR-019 Superseded |
| 1.0     | 2026-01-22 | Initial version                                                   |
