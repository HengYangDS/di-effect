# Architecture Decision Records (ADR)

- **Last Updated**: 2026-03-22
- **Scope**: ADR index and reading guide
- **Status**: Active
- **Reference map**: [ADR Index](ADR_INDEX.md)

Core framework design decisions (`current/ADR-NNN-*.md`).
These cover immutability, layer boundaries, DI system, type system, concurrency, and other
foundational architecture choices. Large ADRs may include a same-named section folder for
appendices; the primary file stays the entry point.

Tooling and process decisions live in a separate directory: [`docs/ssot/dec/`](../dec/README.md).

Superseded records are kept under `archives/` and are not part of the default reading order.
ADR audit materials and supporting analysis live under `reports/`.

---

## Index

### Core, must-read

| ADR                                                       | Title                                    | Topic                | Status   |
| --------------------------------------------------------- | ---------------------------------------- | -------------------- | -------- |
| [ADR-001](current/ADR-001-IMMUTABILITY.md)                | Core Data Structure Immutability         | Core data structures | Accepted |
| [ADR-002](current/ADR-002-EFFECT_FIVE_LAYER.md)           | Five-Layer Effect Architecture           | Core architecture    | Accepted |
| [ADR-004](current/ADR-004-DI_RUN_RETURN.md)               | Injector.run Return Semantics            | Dependency injection | Accepted |
| [ADR-005](current/ADR-005-SCOPE_ABSTRACTION.md)           | Scope Lifecycle Abstraction              | Lifecycle            | Accepted |
| [ADR-009](current/ADR-009-TYPE_VARIABLE_MANAGEMENT.md)    | Type Variable Management                 | Type system          | Accepted |
| [ADR-023](current/ADR-023-RESULT_TYPE_DEFINITION.md)      | Result Type Definition                   | Type system          | Accepted |
| [ADR-028](current/ADR-028-ERROR_CHANNEL_POLICY.md)        | Exception vs Result Error Channel Policy | Error boundary       | Accepted |
| [ADR-029](current/ADR-029-MAPBACKEND_STRATEGY.md)         | MapBackend Strategy and Diagnostics      | Core backends        | Accepted |
| [ADR-030](current/ADR-030-DEPENDENCY_KEY_POLICY.md)       | Dependency Key Identity Policy           | Dependency identity  | Accepted |
| [ADR-032](current/ADR-032-COMPATIBILITY_BASE_BOUNDARY.md) | Compatibility Package Boundary           | Compatibility        | Accepted |
| [ADR-033](current/ADR-033-DEPENDENCY_CYCLE_POLICY.md)     | Dependency Cycle Policy                  | Dependency graph     | Accepted |

### Recommended

| ADR                                                            | Title                                        | Topic                 | Status   |
| -------------------------------------------------------------- | -------------------------------------------- | --------------------- | -------- |
| [ADR-003](current/ADR-003-EFFECT_STANDARDIZATION.md)           | Core Effect Type Standardization             | Type system           | Accepted |
| [ADR-006](current/ADR-006-CONSTRUCTOR_INJECTION.md)            | Constructor Injection Strategy               | Dependency injection  | Accepted |
| [ADR-031](current/ADR-031-FIELD_CAPABILITY_ABSORPTION.md)      | No-Facade Field Capability Absorption        | Capability absorption | Accepted |
| [ADR-007](current/ADR-007-EXCEPTIONS_IMPLEMENTATION.md)        | Framework Exceptions Taxonomy                | Error system          | Accepted |
| [ADR-008](current/ADR-008-BACKPORTS_INTEGRATION.md)            | Backports Integration                        | Compatibility         | Accepted |
| [ADR-010](current/ADR-010-ASYNC_PROCESSING.md)                 | Async Injector Architecture                  | Concurrency           | Accepted |
| [ADR-011](current/ADR-011-OBSERVABILITY_STRATEGY.md)           | Observability Strategy                       | Observability         | Accepted |
| [ADR-012](current/ADR-012-THREAD_SAFETY.md)                    | Thread Safety Strategy                       | Concurrency           | Accepted |
| [ADR-013](current/ADR-013-PROGRESSIVE_COMPILATION.md)          | Progressive Execution Plan Compilation       | Performance           | Accepted |
| [ADR-020](current/ADR-020-ENTERPRISE_ARCHITECTURE.md)          | Enterprise Architecture and Ecosystem Layout | Ecosystem planning    | Accepted |
| [ADR-025](current/ADR-025-OPTIONAL-DEPENDENCIES.md)            | Optional Dependency Resolution Policy        | Dependency management | Accepted |
| [ADR-027](current/ADR-027-HOOK_CONTRACTS.md)                   | Hook Contracts and Event Taxonomy            | Observability         | Accepted |
| [ADR-034](current/ADR-034-PIPELINE_DSL_SPECIFICATION.md)       | Pipeline DSL Extension Contract              | Pipeline DSL          | Accepted |
| [ADR-037](current/ADR-037-IR_FOUNDATION_AND_AUDIT_ENVELOPE.md) | Unified IR Foundation and Audit Envelope     | IR + governance       | Accepted |

### Extensions and optional

| ADR                                                          | Title                                                 | Topic                  | Status     |
| ------------------------------------------------------------ | ----------------------------------------------------- | ---------------------- | ---------- |
| [ADR-014](current/ADR-014-PARALLEL_RESOLUTION.md)            | Synchronous Parallel Dependency Resolution            | Concurrency            | Accepted   |
| [ADR-015](current/ADR-015-OPENTELEMETRY.md)                  | Optional OpenTelemetry Integration                    | Observability          | Accepted   |
| [ADR-016](current/ADR-016-GLOBAL_CACHE.md)                   | Cross-Injector Global Cache Strategy                  | Performance            | Accepted   |
| [ADR-017](current/ADR-017-HKT_SIMULATION.md)                 | Higher-Kinded Types Simulation                        | Type system            | Accepted   |
| [ADR-018](current/ADR-018-GRAPH_PERSISTENCE.md)              | Dependency Graph Export Format                        | Tooling                | Accepted   |
| [ADR-019](archives/ADR-019-VISUALIZATION.md)                 | Dependency Graph Visualization                        | Tooling                | Superseded |
| [ADR-021](current/ADR-021-CONFIG_DSL_SYNTAX_SUGAR.md)        | Configuration Adapter and Syntax Sugar Specification  | Developer experience   | Accepted   |
| [ADR-022](current/ADR-022-OPERATOR_OVERLOADING.md)           | Operator Overloading and Algebraic Laws Specification | API syntax             | Accepted   |
| [ADR-024](current/ADR-024-RESULT_EXTENSIONS.md)              | Optional Result Combinator Extensions                 | API ergonomics         | Accepted   |
| [ADR-026](current/ADR-026-SERIALIZATION_STRATEGY.md)         | Serde Serialization Strategy                          | Serialization          | Accepted   |
| [ADR-035](current/ADR-035-ORCHESTRATION_ADAPTER_CONTRACT.md) | Orchestration Adapter Contract                        | Orchestration adapters | Accepted   |

---

## How to Read

### By priority

Core -> Recommended -> Extensions and optional to build the overall understanding.

### By topic

- **Core architecture**: ADR-001 -> ADR-029 -> ADR-002 -> ADR-003
- **Dependency injection**: ADR-005 -> ADR-006 -> ADR-004
- **Dependency identity and cycles**: ADR-030 -> ADR-033
- **Field capability absorption**: ADR-031 -> ADR-005 -> ADR-006
- **Dependency management**: ADR-025 -> ADR-008
- **Error handling**: ADR-028 -> ADR-023 -> ADR-024 -> ADR-007 -> ADR-004
- **Concurrency and performance**: ADR-010 -> ADR-012 -> ADR-013 -> ADR-014

**Continued**:

- **Observability**: ADR-027 -> ADR-011 -> ADR-015
- **Compatibility boundary**: ADR-032 -> ADR-008 -> ADR-029
- **Serialization**: ADR-026 -> ADR-025 -> ADR-023
- **Pipeline and orchestration**: ADR-034 -> ADR-035 -> ADR-020

---

## ADR Format

ADRs must follow the unified structure (see [ADR Template: [English Title]](templates/ADR_TEMPLATE.md)):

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

---

## ADR Author Checklist

- [ ] Update `ADR_CODE_LINKS.md` with ADR-to-code and code-to-ADR entries.
- [ ] Run `python -m scripts.checks.check_adr_code_links`.

---

## Supporting ADR Artifacts

- [ADR Index (di-effect-core)](ADR_INDEX.md) - ADR reading order SSOT
- [ADR: Dependency Map - di-effect-core](ADR_DEPENDENCY_MAP.md) - ADR dependency map
- [ADR Code Link Registry](ADR_CODE_LINKS.md) - ADR/code bidirectional link registry
- [ADR: Audit Report - di-effect-core End State](reports/ADR_AUDIT_REPORT.md) - ADR audit report and
  SSOT alignment review

---

## Related Documents

### Active documents

- [Implementation Roadmap](../core/05_IMPLEMENTATION_ROADMAP.md)
- [Design Style Guide](../guides/design/01_DESIGN_STYLE_GUIDE.md)
- [Framework Overview](../core/00_FRAMEWORK_OVERVIEW.md)
- [Type System](../core/02_TYPE_SYSTEM.md)
- [Implementation Reference](../core/03_IMPLEMENTATION_REFERENCE.md)

---

## Version History

| Version | Date       | Change                                                            |
| ------- | ---------- | ----------------------------------------------------------------- |
| 3.4     | 2026-02-28 | Require ADR/code link registry updates for new ADRs               |
| 3.3     | 2026-02-28 | Add ADR/code bidirectional link registry                          |
| 3.2     | 2026-01-27 | Promote ADR-034/035 to Accepted (implementation gates defined)    |
| 3.1     | 2026-01-26 | Add ADR-034/035 for pipeline and orchestration contracts          |
| 3.0     | 2026-01-26 | Add ADR-027/028/029, promote ADR-020/024, mark ADR-019 Superseded |
| 1.0     | 2026-01-22 | Initial version                                                   |
