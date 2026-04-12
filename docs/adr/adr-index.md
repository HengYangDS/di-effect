# ADR Index (di-effect-core)

- **Status**: Active
- **Last Updated**: 2026-04-11
- **Reference map**: This document

______________________________________________________________________

## Purpose

This file is the SSOT for ADR reading order and dependency navigation. It does not renumber ADRs or
change filenames.

______________________________________________________________________

## Rules

- ADR IDs are stable and never re-ordered.
- Reading order is defined here, not by numeric IDs.
- New ADRs append with the next available number.
- Superseded ADRs remain but are excluded from the default reading order.
- ADR files live under [`adr/accepted/`](accepted/) (`adr/accepted/ADR-000-TITLE.md`);
  superseded ADRs are stored under [`adr/archives/`](archives/).

______________________________________________________________________

## Status Legend

- Accepted: decision is stable and binding.
- Draft: decision is not finalized; dependents should be Draft or explicitly provisional.
- Superseded: replaced by another ADR, kept for history.

______________________________________________________________________

## Reading Order - SSOT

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

- ADR-032 Compatibility Package Boundary (Accepted)
- ADR-008 Backports Integration (Accepted)

### Superseded - not in reading order

- ADR-019 Dependency Graph Visualization (Superseded; archived under
  [adr-019-visualization.md](archives/adr-019-visualization.md))

______________________________________________________________________

## Canonical List - by ID

| ADR     | Title                                                                | Status     | Scope     | Notes                                                                                                                                                                                                                      |
| ------- | -------------------------------------------------------------------- | ---------- | --------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ADR-001 | Core Data Structure Immutability                                     | Accepted   | Core      | MapBackend strategy in ADR-029                                                                                                                                                                                             |
| ADR-002 | Five-Layer Effect Architecture                                       | Accepted   | Core      | Type list deferred to ADR-003 (SSOT)                                                                                                                                                                                       |
| ADR-003 | Core Effect Type Standardization                                     | Accepted   | Core      | Type set SSOT                                                                                                                                                                                                              |
| ADR-004 | Injector.run Return Semantics                                        | Accepted   | Core      | Depends on ADR-023                                                                                                                                                                                                         |
| ADR-005 | Scope Lifecycle Abstraction                                          | Accepted   | Core      | -                                                                                                                                                                                                                          |
| ADR-006 | Constructor Injection Strategy                                       | Accepted   | Core      | -                                                                                                                                                                                                                          |
| ADR-007 | Framework Exceptions Taxonomy                                        | Accepted   | Core      | Error policy defined in ADR-028                                                                                                                                                                                            |
| ADR-008 | Backports Integration                                                | Accepted   | Module    | -                                                                                                                                                                                                                          |
| ADR-009 | Type Variable Management                                             | Accepted   | Core      | SSOT for core TypeVars                                                                                                                                                                                                     |
| ADR-010 | Async Injector Architecture                                          | Accepted   | Core      | -                                                                                                                                                                                                                          |
| ADR-011 | Observability Strategy                                               | Accepted   | Core      | Hook contracts in ADR-027                                                                                                                                                                                                  |
| ADR-012 | Thread Safety Strategy                                               | Accepted   | Core      | -                                                                                                                                                                                                                          |
| ADR-013 | Progressive Execution Plan Compilation                               | Accepted   | Core      | Shared plan cache optional                                                                                                                                                                                                 |
| ADR-014 | Synchronous Parallel Dependency Resolution                           | Accepted   | Core      | Sync path only                                                                                                                                                                                                             |
| ADR-015 | Optional OpenTelemetry Integration                                   | Accepted   | Module    | Extension index in ADR-020                                                                                                                                                                                                 |
| ADR-016 | Cross-Injector Global Cache Strategy                                 | Accepted   | Core      | -                                                                                                                                                                                                                          |
| ADR-017 | Higher-Kinded Types Simulation                                       | Accepted   | Core      | -                                                                                                                                                                                                                          |
| ADR-018 | Dependency Graph Export Format                                       | Accepted   | Module    | SSOT for graph export; ADR-019 superseded                                                                                                                                                                                  |
| ADR-019 | Dependency Graph Visualization                                       | Superseded | Module    | Merged into ADR-018                                                                                                                                                                                                        |
| ADR-020 | Enterprise Architecture and Ecosystem Layout                         | Accepted   | Global    | Extension index SSOT                                                                                                                                                                                                       |
| ADR-021 | Configuration Adapter and Syntax Sugar Specification                 | Accepted   | Module    | Config adapter boundary                                                                                                                                                                                                    |
| ADR-022 | Operator Overloading and Algebraic Laws Specification                | Accepted   | Core      | -                                                                                                                                                                                                                          |
| ADR-023 | Result Type Definition                                               | Accepted   | Core      | SSOT for Result algebra                                                                                                                                                                                                    |
| ADR-024 | Optional Result Combinator Extensions                                | Accepted   | Module    | -                                                                                                                                                                                                                          |
| ADR-025 | Optional Dependency Resolution Policy                                | Accepted   | Module    | Depends on ADR-027, ADR-028, ADR-020                                                                                                                                                                                       |
| ADR-026 | Serde Serialization Strategy                                         | Accepted   | Module    | Safe encoding SSOT                                                                                                                                                                                                         |
| ADR-027 | Hook Contracts and Event Taxonomy                                    | Accepted   | Core      | Hook SSOT                                                                                                                                                                                                                  |
| ADR-028 | Exception vs Result Error Channel Policy                             | Accepted   | Core      | Error boundary SSOT                                                                                                                                                                                                        |
| ADR-029 | MapBackend Strategy and Diagnostics                                  | Accepted   | Core      | Backend SSOT                                                                                                                                                                                                               |
| ADR-030 | Dependency Key Identity Policy                                       | Accepted   | Core      | DepKey identity SSOT                                                                                                                                                                                                       |
| ADR-031 | No-Facade Field Capability Absorption                                | Accepted   | Core      | Capabilities absorbed; no facade layer                                                                                                                                                                                     |
| ADR-032 | Compatibility Package Boundary                                       | Accepted   | Global    | di-effect-compat split; no core re-exports                                                                                                                                                                                 |
| ADR-033 | Dependency Cycle Policy                                              | Accepted   | Core      | Cycle detection and Lazy breaks                                                                                                                                                                                            |
| ADR-034 | Pipeline DSL Extension Contract                                      | Accepted   | Extension | Implementation gates: determinism tests (spec build/compile) + policy registry ([`di_effect_data/pkgdata/policy/registry.toml`](../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml)) lint       |
| ADR-035 | Orchestration Adapter Contract                                       | Accepted   | Extension | Implementation gates: parity tests + deterministic export ordering + policy registry ([`di_effect_data/pkgdata/policy/registry.toml`](../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml)) lint |
| ADR-036 | Resource Limits and Safety Boundaries Placement                      | Accepted   | Global    | Core vs perf vs observability package boundaries SSOT                                                                                                                                                                      |
| ADR-037 | Unified IR Foundation and Audit Envelope                             | Accepted   | Extension | Pipeline IR + Substrait logical IR + audit envelope                                                                                                                                                                        |
| ADR-038 | Repo Ontology and Projection Control Plane                           | Accepted   | Global    | Repo-wide Truth/Rule/Realization/Proof/State ontology and RepoOS control-plane boundary                                                                                                                                    |
| ADR-039 | Unified Subject-Transition Kernel and Docker-First Local Persistence | Accepted   | Global    | Compresses governance, collaboration, and local runtime persistence into one kernel                                                                                                                                        |
| ADR-040 | Package Topology and Canonical Host Convergence                      | Accepted   | Global    | Narrows the package topology to canonical hosts plus explicit fold targets, with machine SSOT in package metadata policy                                                                                                   |
| ADR-041 | MECE Package Ontology and Extension Modes                            | Accepted   | Global    | Replaces overloaded host thinking with a first-principles dual-track package ontology of shared substrate, system subjects, capability subjects, adapters, surfaces, operations, and proof                                 |
