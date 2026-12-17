---
subject: di-effect:docs:decisions
role: index
state: canonical
relations:
  part_of: ../README.md
---

# Decision Records

Each record keeps the reasons behind one choice: the alternatives that lost, the consequences, and
the condition under which the choice is revisited. A record is not the authority for current
behavior: the code, the OpenSpec specs and `CONTRIBUTING.md` are. To change a page here, follow the
documentation contract that `ethos status --json` names.

Numbers run in order. A number whose record was withdrawn keeps one line with its status, date,
successor and the last Git commit that wrote the file, with the identity the file had there.

Every commit that a record cites is in the published history. What `dev` holds of the work of
2026-10-11 to 2026-11-28 came in as the one commit `6726a0f6a`; a record cites a change of that work
there, with the date on which the work made it.

| Number | Record                                                                                                               |
| ------ | -------------------------------------------------------------------------------------------------------------------- |
| 0001   | [Core Data Structure Immutability](dr-0001-immutability.md)                                                          |
| 0002   | [Five-Layer Effect Architecture](dr-0002-effect-five-layer.md)                                                       |
| 0003   | [Core Effect Type Standardization](dr-0003-effect-standardization.md)                                                |
| 0004   | [Injector.run Return Semantics](dr-0004-di-run-return.md)                                                            |
| 0005   | [Scope Lifecycle Abstraction](dr-0005-scope-abstraction.md)                                                          |
| 0006   | [Constructor Injection Strategy](dr-0006-constructor-injection.md)                                                   |
| 0007   | [Framework Exceptions Taxonomy](dr-0007-exceptions-implementation.md)                                                |
| 0008   | [Backports Integration Retired](dr-0008-backports-integration.md)                                                    |
| 0009   | [Type Variable Management](dr-0009-type-variable-management.md)                                                      |
| 0010   | [Async Injector Architecture](dr-0010-async-processing.md)                                                           |
| 0011   | [Observability Strategy](dr-0011-observability-strategy.md)                                                          |
| 0012   | [Thread Safety Strategy](dr-0012-thread-safety.md)                                                                   |
| 0013   | [Progressive Execution Plan Compilation](dr-0013-progressive-compilation.md)                                         |
| 0014   | [Synchronous Parallel Dependency Resolution](dr-0014-parallel-resolution.md)                                         |
| 0015   | [Optional OpenTelemetry Integration](dr-0015-opentelemetry.md)                                                       |
| 0016   | [Cross-Injector Global Cache Strategy](dr-0016-global-cache.md)                                                      |
| 0017   | [Higher-Kinded Types Simulation](dr-0017-hkt-simulation.md)                                                          |
| 0018   | [Dependency Graph Export Format](dr-0018-graph-persistence.md)                                                       |
| 0019   | Superseded by DR-0018, 2026-01-21; earlier series, `f8e230f3f` 2026-06-10                                            |
| 0020   | [Enterprise Architecture and Ecosystem Layout](dr-0020-enterprise-architecture.md)                                   |
| 0021   | [Configuration Adapter and Syntax Sugar Specification](dr-0021-config-dsl-syntax-sugar.md)                           |
| 0022   | [Operator Overloading and Algebraic Laws](dr-0022-operator-overloading.md)                                           |
| 0023   | [Result Type Definition](dr-0023-result-type-definition.md)                                                          |
| 0024   | [Optional Result Combinator Extensions](dr-0024-result-extensions.md)                                                |
| 0025   | [Optional Dependency Resolution Policy](dr-0025-optional-dependencies.md)                                            |
| 0026   | [Serde Serialization Strategy](dr-0026-serialization-strategy.md)                                                    |
| 0027   | [Hook Contracts and Event Taxonomy](dr-0027-hook-contracts.md)                                                       |
| 0028   | [Exception vs Result Error Channel Policy](dr-0028-error-channel-policy.md)                                          |
| 0029   | [MapBackend Strategy and Diagnostics](dr-0029-mapbackend-strategy.md)                                                |
| 0030   | [Dependency Key Identity Policy](dr-0030-dependency-key-policy.md)                                                   |
| 0031   | [No-Facade Field Capability Absorption](dr-0031-field-capability-absorption.md)                                      |
| 0032   | [Python Runtime Boundary](dr-0032-python-portability-boundary.md)                                                    |
| 0033   | [Dependency Cycle Policy](dr-0033-dependency-cycle-policy.md)                                                        |
| 0034   | [Pipeline DSL Extension Contract](dr-0034-pipeline-dsl-specification.md)                                             |
| 0035   | [Orchestration Adapter Contract](dr-0035-orchestration-adapter-contract.md)                                          |
| 0036   | [Resource Limits and Safety Boundaries Placement](dr-0036-resource-limits-placement.md)                              |
| 0037   | [Unified IR Foundation and Audit Envelope](dr-0037-ir-foundation-and-audit-envelope.md)                              |
| 0038   | Withdrawn 2026-11-14, successor DR-0049, record of 2026-03-26 at `3bdc6e80e` 2026-06-09, as ADR-038                  |
| 0039   | Withdrawn 2026-11-14, successor DR-0049, record of 2026-04-07 at `3bdc6e80e` 2026-06-09, as ADR-039                  |
| 0040   | [Package Topology and Canonical Host Convergence](dr-0040-package-topology-and-canonical-host-convergence.md)        |
| 0041   | [MECE Package Ontology and Extension Modes](dr-0041-mece-package-ontology-and-extension-modes.md)                    |
| 0042   | Withdrawn 2026-11-14, successor DR-0049, record of 2026-03-08 at `3bdc6e80e` 2026-06-09, as DEC-001                  |
| 0043   | Withdrawn 2026-11-14, successor DR-0049, record of 2026-03-08 at `987f9783a` 2026-07-13, as DEC-003                  |
| 0044   | [Python Architecture Checks](dr-0044-architecture-checks-python.md)                                                  |
| 0045   | Withdrawn 2026-11-14, successor DR-0049, record of 2026-03-21 at `3bdc6e80e` 2026-06-09, as DEC-008                  |
| 0046   | Withdrawn 2026-11-14, successor DR-0049, record of 2026-04-07 at `3bdc6e80e` 2026-06-09, as DEC-009                  |
| 0047   | Withdrawn 2026-11-14, successor DR-0049, record of 2026-04-18 at `3bdc6e80e` 2026-06-09, as DEC-010                  |
| 0048   | Withdrawn 2026-11-14, successor DR-0049, record of 2026-04-21 at `3bdc6e80e` 2026-06-09, as DEC-011                  |
| 0049   | [Repository Governance by ETHOS](dr-0049-repository-governance-by-ethos.md)                                          |
| 0050   | [Data Platform Companion Services](dr-0050-data-platform-companion-services.md)                                      |
| 0051   | [The Kit Describes Data and Does Not Enforce Access](dr-0051-the-kit-describes-data-and-does-not-enforce-access.md)  |
| 0052   | [The Repository May Be Published to a Public Forge](dr-0052-publication-to-a-public-forge.md), superseded by DR-0054 |
| 0053   | [Lakehouse Phase 1 Is Accepted Without a Rerun](dr-0053-lakehouse-phase-one-accepted-without-a-rerun.md)             |
| 0054   | [The Repository Is Public on GitHub, With Its Whole History](dr-0054-the-repository-is-public-on-github.md)          |

## Earlier series

Two earlier series named their records ADR and DEC. Each number keeps one line with its status,
successor and the last Git commit that wrote the file.

| Identity | Title                                           | Status     | Date       | Successor | Git origin             |
| -------- | ----------------------------------------------- | ---------- | ---------- | --------- | ---------------------- |
| ADR-019  | Dependency Graph Visualization                  | Superseded | 2026-01-21 | DR-0018   | `f8e230f3f` 2026-06-10 |
| DEC-002  | Architecture Tooling Baseline (Structurizr)     | Superseded | 2026-03-08 | DR-0043   | `3bdc6e80e` 2026-06-09 |
| DEC-005  | Historical SDD Tooling Selection                | Superseded | 2026-02-23 | DR-0045   | `3bdc6e80e` 2026-06-09 |
| DEC-006  | Enterprise Agentic Control Plane                | Superseded | 2026-03-08 | DR-0046   | `3bdc6e80e` 2026-06-09 |
| DEC-007  | Provider Boundary and Single-Master Enforcement | Superseded | 2026-03-08 | DR-0046   | `3bdc6e80e` 2026-06-09 |
