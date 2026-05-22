---
Status: stable
Date: 2026-04-14
---

# ADR Index

- **Status**: Active
- **Last Updated**: 2026-05-13
- **Reference map**: This document

---

## Purpose

This file is the SSOT for ADR reading order and dependency navigation. It does not renumber ADRs or
change filenames.

---

## Rules

- ADR IDs are stable and never re-ordered.
- Reading order is defined here, not by numeric IDs.
- New ADRs append with the next available number.
- Superseded ADRs remain but are excluded from the default reading order.
- ADR files live under [`accepted/`](accepted/) (`accepted/adr-###-slug.md`); superseded ADRs are
  stored under [`archive/`](archive/).

---

## Status Legend

- Accepted: decision is stable and binding.
- Draft: decision is not finalized; dependents should be Draft or explicitly provisional.
- Superseded: replaced by another ADR, kept for history.

---

## Index

<!-- decision-record-index:begin -->

### Accepted

| ADR                                                                                                 | Title                                                                | Authority              | Version | Changed    | Reviewed   |
| --------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------- | ---------------------- | ------- | ---------- | ---------- |
| [ADR-001](accepted/adr-001-immutability.md)                                                         | Core Data Structure Immutability                                     | Architecture authority | 2.12    | 2026-03-01 | 2026-05-13 |
| [ADR-002](accepted/adr-002-effect-five-layer.md)                                                    | Five-Layer Effect Architecture                                       | Architecture authority | 3.5     | 2026-02-28 | 2026-05-13 |
| [ADR-003](accepted/adr-003-effect-standardization.md)                                               | Core Effect Type Standardization                                     | Architecture authority | 2.3     | 2026-02-28 | 2026-05-13 |
| [ADR-004](accepted/adr-004-di-run-return.md)                                                        | Injector.run Return Semantics                                        | Architecture authority | 2.3     | 2026-02-28 | 2026-05-13 |
| [ADR-005](accepted/adr-005-scope-abstraction.md)                                                    | Scope Lifecycle Abstraction                                          | Architecture authority | 2.3     | 2026-02-19 | 2026-05-13 |
| [ADR-006](accepted/adr-006-constructor-injection.md)                                                | Constructor Injection Strategy                                       | Architecture authority | 2.3     | 2026-01-29 | 2026-05-13 |
| [ADR-007](accepted/adr-007-exceptions-implementation.md)                                            | Framework Exceptions Taxonomy                                        | Architecture authority | 3.1     | 2026-01-26 | 2026-05-13 |
| [ADR-008](accepted/adr-008-backports-integration.md)                                                | Backports Integration Retired                                        | Architecture authority | 4.0     | 2026-05-22 | 2026-05-22 |
| [ADR-009](accepted/adr-009-type-variable-management.md)                                             | Type Variable Management                                             | Architecture authority | 3.6     | 2026-02-28 | 2026-05-13 |
| [ADR-010](accepted/adr-010-async-processing.md)                                                     | Async Injector Architecture                                          | Architecture authority | 2.3     | 2026-02-28 | 2026-05-13 |
| [ADR-011](accepted/adr-011-observability-strategy.md)                                               | Observability Strategy                                               | Architecture authority | 2.2     | 2026-01-26 | 2026-05-13 |
| [ADR-012](accepted/adr-012-thread-safety.md)                                                        | Thread Safety Strategy                                               | Architecture authority | 2.2     | 2026-01-26 | 2026-05-13 |
| [ADR-013](accepted/adr-013-progressive-compilation.md)                                              | Progressive Execution Plan Compilation                               | Architecture authority | 2.4     | 2026-01-31 | 2026-05-13 |
| [ADR-014](accepted/adr-014-parallel-resolution.md)                                                  | Synchronous Parallel Dependency Resolution                           | Architecture authority | 2.2     | 2026-01-26 | 2026-05-13 |
| [ADR-015](accepted/adr-015-opentelemetry.md)                                                        | Optional OpenTelemetry Integration                                   | Architecture authority | 2.3     | 2026-01-26 | 2026-05-13 |
| [ADR-016](accepted/adr-016-global-cache.md)                                                         | Cross-Injector Global Cache Strategy                                 | Architecture authority | 2.2     | 2026-01-26 | 2026-05-13 |
| [ADR-017](accepted/adr-017-hkt-simulation.md)                                                       | Higher-Kinded Types Simulation                                       | Architecture authority | 1.3     | 2026-01-26 | 2026-05-13 |
| [ADR-018](accepted/adr-018-graph-persistence.md)                                                    | Dependency Graph Export Format                                       | Architecture authority | 2.3     | 2026-01-26 | 2026-05-13 |
| [ADR-020](accepted/adr-020-enterprise-architecture.md)                                              | Enterprise Architecture and Ecosystem Layout                         | Architecture authority | 1.7     | 2026-02-01 | 2026-05-13 |
| [ADR-021](accepted/adr-021-config-dsl-syntax-sugar.md)                                              | Configuration Adapter and Syntax Sugar Specification                 | Architecture authority | 2.2     | 2026-01-26 | 2026-05-13 |
| [ADR-022](accepted/adr-022-operator-overloading.md)                                                 | Operator Overloading and Algebraic Laws Specification                | Architecture authority | 7.1     | 2026-01-26 | 2026-05-13 |
| [ADR-023](accepted/adr-023-result-type-definition.md)                                               | Result Type Definition                                               | Architecture authority | 4.9     | 2026-02-28 | 2026-05-13 |
| [ADR-024](accepted/adr-024-result-extensions.md)                                                    | Optional Result Combinator Extensions                                | Architecture authority | 1.5     | 2026-02-28 | 2026-05-13 |
| [ADR-025](accepted/adr-025-optional-dependencies.md)                                                | Optional Dependency Resolution Policy                                | Architecture authority | 1.5     | 2026-02-18 | 2026-05-13 |
| [ADR-026](accepted/adr-026-serialization-strategy.md)                                               | Serde Serialization Strategy                                         | Architecture authority | 1.5     | 2026-02-19 | 2026-05-13 |
| [ADR-027](accepted/adr-027-hook-contracts.md)                                                       | Hook Contracts and Event Taxonomy                                    | Architecture authority | 1.4     | 2026-02-18 | 2026-05-13 |
| [ADR-028](accepted/adr-028-error-channel-policy.md)                                                 | Exception vs Result Error Channel Policy                             | Architecture authority | 1.1     | 2026-02-28 | 2026-05-13 |
| [ADR-029](accepted/adr-029-mapbackend-strategy.md)                                                  | MapBackend Strategy and Diagnostics                                  | Architecture authority | 1.6     | 2026-03-01 | 2026-05-13 |
| [ADR-030](accepted/adr-030-dependency-key-policy.md)                                                | Dependency Key Identity Policy                                       | Architecture authority | 1.1     | 2026-01-26 | 2026-05-13 |
| [ADR-031](accepted/adr-031-field-capability-absorption.md)                                          | No-Facade Field Capability Absorption                                | Architecture authority | 2.0     | 2026-01-26 | 2026-05-13 |
| [ADR-032](accepted/adr-032-python-portability-boundary.md)                                          | Python Runtime Boundary                                              | Architecture authority | 2.0     | 2026-05-22 | 2026-05-22 |
| [ADR-033](accepted/adr-033-dependency-cycle-policy.md)                                              | Dependency Cycle Policy                                              | Architecture authority | 1.0     | 2026-01-26 | 2026-05-13 |
| [ADR-034](accepted/adr-034-pipeline-dsl-specification.md)                                           | Pipeline DSL Extension Contract                                      | Architecture authority | 1.2     | 2026-02-11 | 2026-05-13 |
| [ADR-035](accepted/adr-035-orchestration-adapter-contract.md)                                       | Orchestration Adapter Contract                                       | Architecture authority | 1.1     | 2026-04-19 | 2026-05-13 |
| [ADR-036](accepted/adr-036-resource-limits-placement.md)                                            | Resource Limits and Safety Boundaries Placement                      | Architecture authority | 1.4     | 2026-02-20 | 2026-05-13 |
| [ADR-037](accepted/adr-037-ir-foundation-and-audit-envelope.md)                                     | Unified IR Foundation and Audit Envelope                             | Architecture authority | 1.1     | 2026-02-27 | 2026-05-13 |
| [ADR-038](accepted/adr-038-repo-ontology-and-projection-control-plane.md)                           | Repo Ontology and Projection Control Plane                           | Architecture authority | 1.0     | 2026-03-26 | 2026-05-13 |
| [ADR-039](accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md) | Unified Subject-Transition Kernel and Docker-First Local Persistence | Architecture authority | 1.1     | 2026-04-19 | 2026-05-13 |
| [ADR-040](accepted/adr-040-package-topology-and-canonical-host-convergence.md)                      | Package Topology and Canonical Host Convergence                      | Architecture authority | 1.4     | 2026-05-12 | 2026-05-13 |
| [ADR-041](accepted/adr-041-mece-package-ontology-and-extension-modes.md)                            | MECE Package Ontology and Extension Modes                            | Architecture authority | 1.2     | 2026-05-12 | 2026-05-13 |

### Superseded

| ADR                                         | Title                          | Authority              | Version | Changed    | Reviewed   |
| ------------------------------------------- | ------------------------------ | ---------------------- | ------- | ---------- | ---------- |
| [ADR-019](archive/adr-019-visualization.md) | Dependency Graph Visualization | Architecture authority | 3.0     | 2026-01-26 | 2026-05-13 |

<!-- decision-record-index:end -->

---

## Reading Order

### Semantic foundations

- ADR-009 Type Variable Management (Accepted)
- ADR-023 Result Type Definition (Accepted)
- ADR-028 Exception vs Result Error Channel Policy (Accepted)
- ADR-026 Serde Serialization Strategy (Accepted)
- ADR-007 Framework Exceptions Taxonomy (Accepted)
- ADR-003 Core Effect Type Standardization (Accepted)

### Architecture and type abstraction

- ADR-002 Five-Layer Effect Architecture (Accepted)
- ADR-017 Higher-Kinded Types Simulation (Accepted)
- ADR-022 Operator Overloading and Algebraic Laws Specification (Accepted)
- ADR-021 Configuration Adapter and Syntax Sugar Specification (Accepted)

### Repository architecture and governance

- ADR-038 Repo Ontology and Projection Control Plane (Accepted)
- ADR-039 Unified Subject-Transition Kernel and Docker-First Local Persistence (Accepted)
- ADR-040 Package Topology and Canonical Host Convergence (Accepted)
- ADR-041 MECE Package Ontology and Extension Modes (Accepted)

### Runtime and lifecycle

- ADR-001 Core Data Structure Immutability (Accepted)
- ADR-029 MapBackend Strategy and Diagnostics (Accepted)
- ADR-030 Dependency Key Identity Policy (Accepted)
- ADR-005 Scope Lifecycle Abstraction (Accepted)
- ADR-006 Constructor Injection Strategy (Accepted)
- ADR-031 No-Facade Field Capability Absorption (Accepted)
- ADR-004 Injector.run Return Semantics (Accepted)

**Continued**:

- ADR-012 Thread Safety Strategy (Accepted)
- ADR-010 Async Injector Architecture (Accepted)
- ADR-014 Synchronous Parallel Dependency Resolution (Accepted)
- ADR-013 Progressive Execution Plan Compilation (Accepted)
- ADR-033 Dependency Cycle Policy (Accepted)
- ADR-016 Cross-Injector Global Cache Strategy (Accepted)

### Observability and extension

- ADR-027 Hook Contracts and Event Taxonomy (Accepted)
- ADR-011 Observability Strategy (Accepted)
- ADR-015 Optional OpenTelemetry Integration (Accepted)
- ADR-025 Optional Dependency Resolution Policy (Accepted)
- ADR-024 Optional Result Combinator Extensions (Accepted)
- ADR-020 Enterprise Architecture and Ecosystem Layout (Accepted)
- ADR-036 Resource Limits and Safety Boundaries Placement (Accepted)
- ADR-034 Pipeline DSL Extension Contract (Accepted)

**Continued**:

- ADR-035 Orchestration Adapter Contract (Accepted)
- ADR-037 Unified IR Foundation and Audit Envelope (Accepted)

### Tooling and diagnostics

- ADR-018 Dependency Graph Export Format (Accepted)

### Compatibility and base policy

- ADR-032 Python Portability Package Boundary (Accepted)
- ADR-008 Backports Integration (Accepted)

### Superseded - not in reading order

- ADR-019 Dependency Graph Visualization (Superseded; archived under
  [adr-019-visualization.md](archive/adr-019-visualization.md))
