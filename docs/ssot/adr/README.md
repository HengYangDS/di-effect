# Architecture Decision Records (ADR)

- **Last Updated**: 2026-02-28
- **Scope**: ADR index and reading guide
- **Status**: Active
- **Reference map**: [ADR Index](ADR_INDEX.md)

Each ADR lives in its own directory with a single entrypoint file: `ADR-000-TITLE/ADR-000-TITLE.md`.
Large ADRs can be split into `NN_SECTION.md` files inside the same directory. Superseded ADRs are
kept under `archives/` and are not part of the default reading order.

---

## Index

### P0 - Core, must-read

| ADR                                                                                   | Title                                    | Topic                | Status   |
| ------------------------------------------------------------------------------------- | ---------------------------------------- | -------------------- | -------- |
| [ADR-001](ADR-001-IMMUTABILITY/ADR-001-IMMUTABILITY.md)                               | Core Data Structure Immutability         | Core data structures | Accepted |
| [ADR-002](ADR-002-EFFECT_FIVE_LAYER/ADR-002-EFFECT_FIVE_LAYER.md)                     | Five-Layer Effect Architecture           | Core architecture    | Accepted |
| [ADR-004](ADR-004-DI_RUN_RETURN/ADR-004-DI_RUN_RETURN.md)                             | Injector.run Return Semantics            | Dependency injection | Accepted |
| [ADR-005](ADR-005-SCOPE_ABSTRACTION/ADR-005-SCOPE_ABSTRACTION.md)                     | Scope Lifecycle Abstraction              | Lifecycle            | Accepted |
| [ADR-009](ADR-009-TYPE_VARIABLE_MANAGEMENT/ADR-009-TYPE_VARIABLE_MANAGEMENT.md)       | Type Variable Management                 | Type system          | Accepted |
| [ADR-023](ADR-023-RESULT_TYPE_DEFINITION/ADR-023-RESULT_TYPE_DEFINITION.md)           | Result Type Definition                   | Type system          | Accepted |
| [ADR-028](ADR-028-ERROR_CHANNEL_POLICY/ADR-028-ERROR_CHANNEL_POLICY.md)               | Exception vs Result Error Channel Policy | Error boundary       | Accepted |
| [ADR-029](ADR-029-MAPBACKEND_STRATEGY/ADR-029-MAPBACKEND_STRATEGY.md)                 | MapBackend Strategy and Diagnostics      | Core backends        | Accepted |
| [ADR-030](ADR-030-DEPENDENCY_KEY_POLICY/ADR-030-DEPENDENCY_KEY_POLICY.md)             | Dependency Key Identity Policy           | Dependency identity  | Accepted |
| [ADR-032](ADR-032-COMPATIBILITY_BASE_BOUNDARY/ADR-032-COMPATIBILITY_BASE_BOUNDARY.md) | Compatibility Package Boundary           | Compatibility        | Accepted |
| [ADR-033](ADR-033-DEPENDENCY_CYCLE_POLICY/ADR-033-DEPENDENCY_CYCLE_POLICY.md)         | Dependency Cycle Policy                  | Dependency graph     | Accepted |

### P1 - Recommended

| ADR                                                                                             | Title                                        | Topic                 | Status   |
| ----------------------------------------------------------------------------------------------- | -------------------------------------------- | --------------------- | -------- |
| [ADR-003](ADR-003-EFFECT_STANDARDIZATION/ADR-003-EFFECT_STANDARDIZATION.md)                     | Core Effect Type Standardization             | Type system           | Accepted |
| [ADR-006](ADR-006-CONSTRUCTOR_INJECTION/ADR-006-CONSTRUCTOR_INJECTION.md)                       | Constructor Injection Strategy               | Dependency injection  | Accepted |
| [ADR-031](ADR-031-FIELD_CAPABILITY_ABSORPTION/ADR-031-FIELD_CAPABILITY_ABSORPTION.md)           | No-Facade Field Capability Absorption        | Capability absorption | Accepted |
| [ADR-007](ADR-007-EXCEPTIONS_IMPLEMENTATION/ADR-007-EXCEPTIONS_IMPLEMENTATION.md)               | Framework Exceptions Taxonomy                | Error system          | Accepted |
| [ADR-008](ADR-008-BACKPORTS_INTEGRATION/ADR-008-BACKPORTS_INTEGRATION.md)                       | Backports Integration                        | Compatibility         | Accepted |
| [ADR-010](ADR-010-ASYNC_PROCESSING/ADR-010-ASYNC_PROCESSING.md)                                 | Async Injector Architecture                  | Concurrency           | Accepted |
| [ADR-011](ADR-011-OBSERVABILITY_STRATEGY/ADR-011-OBSERVABILITY_STRATEGY.md)                     | Observability Strategy                       | Observability         | Accepted |
| [ADR-012](ADR-012-THREAD_SAFETY/ADR-012-THREAD_SAFETY.md)                                       | Thread Safety Strategy                       | Concurrency           | Accepted |
| [ADR-013](ADR-013-PROGRESSIVE_COMPILATION/ADR-013-PROGRESSIVE_COMPILATION.md)                   | Progressive Execution Plan Compilation       | Performance           | Accepted |
| [ADR-020](ADR-020-ENTERPRISE_ARCHITECTURE/ADR-020-ENTERPRISE_ARCHITECTURE.md)                   | Enterprise Architecture and Ecosystem Layout | Ecosystem planning    | Accepted |
| [ADR-025](ADR-025-OPTIONAL-DEPENDENCIES/ADR-025-OPTIONAL-DEPENDENCIES.md)                       | Optional Dependency Resolution Policy        | Dependency management | Accepted |
| [ADR-027](ADR-027-HOOK_CONTRACTS/ADR-027-HOOK_CONTRACTS.md)                                     | Hook Contracts and Event Taxonomy            | Observability         | Accepted |
| [ADR-034](ADR-034-PIPELINE_DSL_SPECIFICATION/ADR-034-PIPELINE_DSL_SPECIFICATION.md)             | Pipeline DSL Extension Contract              | Pipeline DSL          | Accepted |
| [ADR-037](ADR-037-IR_FOUNDATION_AND_AUDIT_ENVELOPE/ADR-037-IR_FOUNDATION_AND_AUDIT_ENVELOPE.md) | Unified IR Foundation and Audit Envelope     | IR + governance       | Accepted |

### P2 - Extensions and optional

| ADR                                                                                         | Title                                                 | Topic                  | Status     |
| ------------------------------------------------------------------------------------------- | ----------------------------------------------------- | ---------------------- | ---------- |
| [ADR-014](ADR-014-PARALLEL_RESOLUTION/ADR-014-PARALLEL_RESOLUTION.md)                       | Synchronous Parallel Dependency Resolution            | Concurrency            | Accepted   |
| [ADR-015](ADR-015-OPENTELEMETRY/ADR-015-OPENTELEMETRY.md)                                   | Optional OpenTelemetry Integration                    | Observability          | Accepted   |
| [ADR-016](ADR-016-GLOBAL_CACHE/ADR-016-GLOBAL_CACHE.md)                                     | Cross-Injector Global Cache Strategy                  | Performance            | Accepted   |
| [ADR-017](ADR-017-HKT_SIMULATION/ADR-017-HKT_SIMULATION.md)                                 | Higher-Kinded Types Simulation                        | Type system            | Accepted   |
| [ADR-018](ADR-018-GRAPH_PERSISTENCE/ADR-018-GRAPH_PERSISTENCE.md)                           | Dependency Graph Export Format                        | Tooling                | Accepted   |
| [ADR-019](archives/ADR-019-VISUALIZATION/ADR-019-VISUALIZATION.md)                          | Dependency Graph Visualization                        | Tooling                | Superseded |
| [ADR-021](ADR-021-CONFIG_DSL_SYNTAX_SUGAR/ADR-021-CONFIG_DSL_SYNTAX_SUGAR.md)               | Configuration Adapter and Syntax Sugar Specification  | Developer experience   | Accepted   |
| [ADR-022](ADR-022-OPERATOR_OVERLOADING/ADR-022-OPERATOR_OVERLOADING.md)                     | Operator Overloading and Algebraic Laws Specification | API syntax             | Accepted   |
| [ADR-024](ADR-024-RESULT_EXTENSIONS/ADR-024-RESULT_EXTENSIONS.md)                           | Optional Result Combinator Extensions                 | API ergonomics         | Accepted   |
| [ADR-026](ADR-026-SERIALIZATION_STRATEGY/ADR-026-SERIALIZATION_STRATEGY.md)                 | Serde Serialization Strategy                          | Serialization          | Accepted   |
| [ADR-035](ADR-035-ORCHESTRATION_ADAPTER_CONTRACT/ADR-035-ORCHESTRATION_ADAPTER_CONTRACT.md) | Orchestration Adapter Contract                        | Orchestration adapters | Accepted   |

---

## How to Read

### By priority

P0 -> P1 -> P2 to build the overall understanding.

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

ADRs must follow the unified structure (see [ADR_TEMPLATE.md](templates/ADR_TEMPLATE.md)):

```markdown
# ADR-XXX: Title

- **Decision Makers**: ...
- **Priority**: ...
- **Status**: Draft / Accepted / Superseded
- **Decision Date**: YYYY-MM-DD
- **Updated**: YYYY-MM-DD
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

- [ADR_INDEX.md](ADR_INDEX.md) - ADR reading order SSOT
- [ADR_DEPENDENCY_MAP.md](ADR_DEPENDENCY_MAP.md) - ADR dependency map
- [ADR_CODE_LINKS.md](ADR_CODE_LINKS.md) - ADR/code bidirectional link registry
- [ADR_AUDIT_REPORT.md](ADR_AUDIT_REPORT.md) - ADR audit report and SSOT alignment review

---

## Related Documents

### Active documents

- [Implementation Guide](../core/05/01_IMPLEMENTATION_GUIDE.md)
- [Design Style Guide](../guides/design/01_DESIGN_STYLE_GUIDE.md)
- [Quick Start](../core/00/01_QUICK_START.md)
- [Core Types](../core/03/01_CORE_TYPES_IMPLEMENTATION.md)
- [Injector System](../core/03/02_DI_SYSTEM.md)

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
