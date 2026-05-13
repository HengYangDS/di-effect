---
Status: stable
Date: 2026-04-14
---

# Architecture Decision Records (ADR)

- **Last Updated**: 2026-05-13
- **Scope**: ADR index and reading guide
- **Status**: Active
- **Reference map**: [ADR Index](adr-index.md)

Core framework design decisions under [`accepted/`](accepted/) (`accepted/adr-###-slug.md`). These
cover immutability, layer boundaries, DI system, type system, concurrency, and other foundational
architecture choices. Large ADRs may include a same-named section folder for appendices; the primary
file stays the entry point.

Tooling and process decisions live in a separate directory: [`docs/dec/`](../dec/README.md).

Superseded records are kept under [`archive/`](archive/) and are not part of the default reading
order. ADR audit materials and supporting analysis live under [`reports/`](reports/). ADR/DEC
lifecycle, versioning, supersession, and gate semantics are defined by the
[Decision Record Operating Model](../guides/reference/decision-record-operating-model.md).

---

## Index

<!-- decision-record-index:begin -->

### Accepted

| ADR                                                                                                 | Title                                                                | Version | Changed    | Reviewed   |
| --------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------- | ------- | ---------- | ---------- |
| [ADR-001](accepted/adr-001-immutability.md)                                                         | Core Data Structure Immutability                                     | 2.12    | 2026-03-01 | 2026-05-13 |
| [ADR-002](accepted/adr-002-effect-five-layer.md)                                                    | Five-Layer Effect Architecture                                       | 3.5     | 2026-02-28 | 2026-05-13 |
| [ADR-003](accepted/adr-003-effect-standardization.md)                                               | Core Effect Type Standardization                                     | 2.3     | 2026-02-28 | 2026-05-13 |
| [ADR-004](accepted/adr-004-di-run-return.md)                                                        | Injector.run Return Semantics                                        | 2.3     | 2026-02-28 | 2026-05-13 |
| [ADR-005](accepted/adr-005-scope-abstraction.md)                                                    | Scope Lifecycle Abstraction                                          | 2.3     | 2026-02-19 | 2026-05-13 |
| [ADR-006](accepted/adr-006-constructor-injection.md)                                                | Constructor Injection Strategy                                       | 2.3     | 2026-01-29 | 2026-05-13 |
| [ADR-007](accepted/adr-007-exceptions-implementation.md)                                            | Framework Exceptions Taxonomy                                        | 3.1     | 2026-01-26 | 2026-05-13 |
| [ADR-008](accepted/adr-008-backports-integration.md)                                                | Backports Integration                                                | 3.11    | 2026-04-01 | 2026-05-13 |
| [ADR-009](accepted/adr-009-type-variable-management.md)                                             | Type Variable Management                                             | 3.6     | 2026-02-28 | 2026-05-13 |
| [ADR-010](accepted/adr-010-async-processing.md)                                                     | Async Injector Architecture                                          | 2.3     | 2026-02-28 | 2026-05-13 |
| [ADR-011](accepted/adr-011-observability-strategy.md)                                               | Observability Strategy                                               | 2.2     | 2026-01-26 | 2026-05-13 |
| [ADR-012](accepted/adr-012-thread-safety.md)                                                        | Thread Safety Strategy                                               | 2.2     | 2026-01-26 | 2026-05-13 |
| [ADR-013](accepted/adr-013-progressive-compilation.md)                                              | Progressive Execution Plan Compilation                               | 2.4     | 2026-01-31 | 2026-05-13 |
| [ADR-014](accepted/adr-014-parallel-resolution.md)                                                  | Synchronous Parallel Dependency Resolution                           | 2.2     | 2026-01-26 | 2026-05-13 |
| [ADR-015](accepted/adr-015-opentelemetry.md)                                                        | Optional OpenTelemetry Integration                                   | 2.3     | 2026-01-26 | 2026-05-13 |
| [ADR-016](accepted/adr-016-global-cache.md)                                                         | Cross-Injector Global Cache Strategy                                 | 2.2     | 2026-01-26 | 2026-05-13 |
| [ADR-017](accepted/adr-017-hkt-simulation.md)                                                       | Higher-Kinded Types Simulation                                       | 1.3     | 2026-01-26 | 2026-05-13 |
| [ADR-018](accepted/adr-018-graph-persistence.md)                                                    | Dependency Graph Export Format                                       | 2.3     | 2026-01-26 | 2026-05-13 |
| [ADR-020](accepted/adr-020-enterprise-architecture.md)                                              | Enterprise Architecture and Ecosystem Layout                         | 1.7     | 2026-02-01 | 2026-05-13 |
| [ADR-021](accepted/adr-021-config-dsl-syntax-sugar.md)                                              | Configuration Adapter and Syntax Sugar Specification                 | 2.2     | 2026-01-26 | 2026-05-13 |
| [ADR-022](accepted/adr-022-operator-overloading.md)                                                 | Operator Overloading and Algebraic Laws Specification                | 7.1     | 2026-01-26 | 2026-05-13 |
| [ADR-023](accepted/adr-023-result-type-definition.md)                                               | Result Type Definition                                               | 4.9     | 2026-02-28 | 2026-05-13 |
| [ADR-024](accepted/adr-024-result-extensions.md)                                                    | Optional Result Combinator Extensions                                | 1.5     | 2026-02-28 | 2026-05-13 |
| [ADR-025](accepted/adr-025-optional-dependencies.md)                                                | Optional Dependency Resolution Policy                                | 1.5     | 2026-02-18 | 2026-05-13 |
| [ADR-026](accepted/adr-026-serialization-strategy.md)                                               | Serde Serialization Strategy                                         | 1.5     | 2026-02-19 | 2026-05-13 |
| [ADR-027](accepted/adr-027-hook-contracts.md)                                                       | Hook Contracts and Event Taxonomy                                    | 1.4     | 2026-02-18 | 2026-05-13 |
| [ADR-028](accepted/adr-028-error-channel-policy.md)                                                 | Exception vs Result Error Channel Policy                             | 1.1     | 2026-02-28 | 2026-05-13 |
| [ADR-029](accepted/adr-029-mapbackend-strategy.md)                                                  | MapBackend Strategy and Diagnostics                                  | 1.6     | 2026-03-01 | 2026-05-13 |
| [ADR-030](accepted/adr-030-dependency-key-policy.md)                                                | Dependency Key Identity Policy                                       | 1.1     | 2026-01-26 | 2026-05-13 |
| [ADR-031](accepted/adr-031-field-capability-absorption.md)                                          | No-Facade Field Capability Absorption                                | 2.0     | 2026-01-26 | 2026-05-13 |
| [ADR-032](accepted/adr-032-python-portability-boundary.md)                                          | Python Portability Package Boundary                                  | 1.7     | 2026-04-01 | 2026-05-13 |
| [ADR-033](accepted/adr-033-dependency-cycle-policy.md)                                              | Dependency Cycle Policy                                              | 1.0     | 2026-01-26 | 2026-05-13 |
| [ADR-034](accepted/adr-034-pipeline-dsl-specification.md)                                           | Pipeline DSL Extension Contract                                      | 1.2     | 2026-02-11 | 2026-05-13 |
| [ADR-035](accepted/adr-035-orchestration-adapter-contract.md)                                       | Orchestration Adapter Contract                                       | 1.1     | 2026-04-19 | 2026-05-13 |
| [ADR-036](accepted/adr-036-resource-limits-placement.md)                                            | Resource Limits and Safety Boundaries Placement                      | 1.4     | 2026-02-20 | 2026-05-13 |
| [ADR-037](accepted/adr-037-ir-foundation-and-audit-envelope.md)                                     | Unified IR Foundation and Audit Envelope                             | 1.1     | 2026-02-27 | 2026-05-13 |
| [ADR-038](accepted/adr-038-repo-ontology-and-projection-control-plane.md)                           | Repo Ontology and Projection Control Plane                           | 1.0     | 2026-03-26 | 2026-05-13 |
| [ADR-039](accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md) | Unified Subject-Transition Kernel and Docker-First Local Persistence | 1.1     | 2026-04-19 | 2026-05-13 |
| [ADR-040](accepted/adr-040-package-topology-and-canonical-host-convergence.md)                      | Package Topology and Canonical Host Convergence                      | 1.4     | 2026-05-12 | 2026-05-13 |
| [ADR-041](accepted/adr-041-mece-package-ontology-and-extension-modes.md)                            | MECE Package Ontology and Extension Modes                            | 1.2     | 2026-05-12 | 2026-05-13 |

### Superseded

| ADR                                         | Title                          | Version | Changed    | Reviewed   |
| ------------------------------------------- | ------------------------------ | ------- | ---------- | ---------- |
| [ADR-019](archive/adr-019-visualization.md) | Dependency Graph Visualization | 3.0     | 2026-01-26 | 2026-05-13 |

<!-- decision-record-index:end -->

---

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
- **Field capability absorption**: [ADR-031](accepted/adr-031-field-capability-absorption.md) ->
  [ADR-005](accepted/adr-005-scope-abstraction.md) ->
  [ADR-006](accepted/adr-006-constructor-injection.md)
- **Dependency management**: [ADR-025](accepted/adr-025-optional-dependencies.md) ->
  [ADR-008](accepted/adr-008-backports-integration.md)
- **Error handling**: [ADR-028](accepted/adr-028-error-channel-policy.md) ->
  [ADR-023](accepted/adr-023-result-type-definition.md) ->
  [ADR-024](accepted/adr-024-result-extensions.md) ->
  [ADR-007](accepted/adr-007-exceptions-implementation.md) ->
  [ADR-004](accepted/adr-004-di-run-return.md)
- **Concurrency and performance**: [ADR-010](accepted/adr-010-async-processing.md) ->
  [ADR-012](accepted/adr-012-thread-safety.md) ->
  [ADR-013](accepted/adr-013-progressive-compilation.md) ->
  [ADR-014](accepted/adr-014-parallel-resolution.md) ->
  [ADR-036](accepted/adr-036-resource-limits-placement.md)

**Continued**:

- **Observability**: [ADR-027](accepted/adr-027-hook-contracts.md) ->
  [ADR-011](accepted/adr-011-observability-strategy.md) ->
  [ADR-015](accepted/adr-015-opentelemetry.md)
- **Python-portability boundary**: [ADR-032](accepted/adr-032-python-portability-boundary.md) ->
  [ADR-008](accepted/adr-008-backports-integration.md) ->
  [ADR-029](accepted/adr-029-mapbackend-strategy.md)
- **Serialization**: [ADR-026](accepted/adr-026-serialization-strategy.md) ->
  [ADR-025](accepted/adr-025-optional-dependencies.md) ->
  [ADR-023](accepted/adr-023-result-type-definition.md)
- **Pipeline and orchestration**: [ADR-034](accepted/adr-034-pipeline-dsl-specification.md) ->
  [ADR-035](accepted/adr-035-orchestration-adapter-contract.md) ->
  [ADR-037](accepted/adr-037-ir-foundation-and-audit-envelope.md) ->
  [ADR-020](accepted/adr-020-enterprise-architecture.md)
- **Repository governance and package ontology**:
  [ADR-038](accepted/adr-038-repo-ontology-and-projection-control-plane.md) ->
  [ADR-039](accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md)
  -> [ADR-040](accepted/adr-040-package-topology-and-canonical-host-convergence.md) ->
  [ADR-041](accepted/adr-041-mece-package-ontology-and-extension-modes.md)

---

## ADR Format

ADRs must follow the unified structure (see
[ADR Template: [English Title]](templates/adr-template.md)):

```markdown
---
id: ADR-0000-short-slug
kind: ADR
status: Draft
owner: architecture-committee
date: YYYY-MM-DD
decision_version: X.Y
decision_changed: YYYY-MM-DD
record_reviewed: YYYY-MM-DD
summary: '[one-line summary]'
supersedes:
superseded_by:
links:
---

# ADR-0000: Concise Decision Title

- **Decision Makers**: ...
- **Priority**: ...
- **Status**: Draft / Accepted / Superseded
- **Decision Date**: YYYY-MM-DD
- **Decision Version**: X.Y
- **Decision Change Date**: YYYY-MM-DD
- **Record Review Date**: YYYY-MM-DD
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
## Decision Change Ledger
```

Primary ADR frontmatter uses the same machine-readable decision schema as DEC frontmatter. Body
metadata remains the human-readable mirror, and date/version frontmatter fields must match it. The
canonical field order is part of the machine contract, and the frontmatter block must be followed by
one blank line before the H1.

---

## ADR Author Checklist

- [ ] Update the forward ADR-to-code rows in [`adr-code-links.md`](adr-code-links.md) with concrete
  impact text for each bound path group.
- [ ] Regenerate derived code-to-ADR rows with
  `di-effect docs check quality adr-code-links --update-derived`.
- [ ] Keep canonical frontmatter, body metadata, and Decision Change Ledger aligned.
- [ ] For semantic ADR revisions, run `di-effect docs decision update --from-version ... --dry-run`,
  review the planned transition, then rerun without `--dry-run`.
- [ ] Use concrete ledger evidence: body section, OpenSpec change/spec, proof, registry, or review
  artifact; do not use placeholder text such as `Decision body`, `test`, or `unit test`; do not use
  a single broad anchor such as `[Decision](#decision)`.
- [ ] Run `di-effect docs check quality adr-code-links`.
- [ ] Run `di-effect docs check quality adr-metadata`.

---

## Supporting ADR Artifacts

- [ADR Index (di-effect-core)](adr-index.md) - ADR reading order SSOT
- [ADR: Dependency Map - di-effect-core](adr-dependency-map.md) - ADR dependency map
- [ADR Code Link Registry](adr-code-links.md) - ADR/code bidirectional link registry
- [Decision Record Operating Model](../guides/reference/decision-record-operating-model.md) - shared
  ADR/DEC lifecycle and versioning contract
- [ADR: Audit Report - di-effect-core End State](reports/adr-audit-report.md) - ADR audit report and
  SSOT alignment review

---

## Related Documents

### Active documents

- [Implementation Roadmap](../architecture/implementation-roadmap.md)
- [Design Style Guide](../guides/design/design-style-guide.md)
- [Framework Overview](../architecture/framework-overview.md)
- [Type System](../architecture/type-system.md)
- [Implementation Reference](../architecture/implementation-reference.md)

---

## Version History

| Version | Date       | Change                                                            |
| ------- | ---------- | ----------------------------------------------------------------- |
| 3.11    | 2026-05-13 | Reject broad-only ADR ledger evidence anchors                     |
| 3.10    | 2026-05-13 | Require concrete ADR ledger evidence in history gates             |
| 3.9     | 2026-05-13 | Require ordered machine frontmatter and concrete ADR impact links |
| 3.8     | 2026-05-13 | Require canonical ADR decision frontmatter                        |
| 3.7     | 2026-05-13 | Point semantic ADR updates at guarded authoring command           |
| 3.6     | 2026-05-12 | Link decision-record operating model and decision-version field   |
| 3.5     | 2026-05-12 | Add ADR-036 through ADR-041 coverage and reading paths            |
| 3.4     | 2026-02-28 | Require ADR/code link registry updates for new ADRs               |
| 3.3     | 2026-02-28 | Add ADR/code bidirectional link registry                          |
| 3.2     | 2026-01-27 | Promote ADR-034/035 to Accepted (implementation gates defined)    |
| 3.1     | 2026-01-26 | Add ADR-034/035 for pipeline and orchestration contracts          |
| 3.0     | 2026-01-26 | Add ADR-027/028/029, promote ADR-020/024, mark ADR-019 Superseded |
| 1.0     | 2026-01-22 | Initial version                                                   |
