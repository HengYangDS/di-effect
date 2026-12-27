---
subject: di-effect:docs:decisions
role: index
state: canonical
relations:
  part_of: ../README.md
---

# Decision Records

Purpose: list the decision records of di-effect by number, with the status of each and the day it was decided.

See also: the Docs Registry contract at `docs/governance/docs-registry.md`, which `ethos status --json` names among the documentation sources; it fixes this page's form and the metadata, body and marks of each record.

| Record                                                                                                                                                                            | Status                       | Date       |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------- | ---------- |
| [DR-0001: Core Data Structure Immutability](dr-0001-immutability.md)                                                                                                              | Accepted                     | 2026-01-23 |
| [DR-0002: Five-Layer Effect Architecture](dr-0002-effect-five-layer.md)                                                                                                           | Accepted                     | 2026-01-21 |
| [DR-0003: Core Effect Type Standardization](dr-0003-effect-standardization.md)                                                                                                    | Accepted                     | 2026-01-21 |
| [DR-0004: Injector.run Return Semantics](dr-0004-di-run-return.md)                                                                                                                | Accepted                     | 2026-01-21 |
| [DR-0005: Scope Lifecycle Abstraction](dr-0005-scope-abstraction.md)                                                                                                              | Accepted                     | 2026-01-21 |
| [DR-0006: Constructor Injection Strategy](dr-0006-constructor-injection.md)                                                                                                       | Accepted                     | 2026-01-21 |
| [DR-0007: Framework Exceptions Taxonomy](dr-0007-exceptions-implementation.md)                                                                                                    | Accepted                     | 2026-01-21 |
| [DR-0008: Backports Integration Retired](dr-0008-backports-integration.md)                                                                                                        | Accepted                     | 2026-01-21 |
| [DR-0009: Type Variable Management](dr-0009-type-variable-management.md)                                                                                                          | Accepted                     | 2026-01-26 |
| [DR-0010: Async Injector Architecture](dr-0010-async-processing.md)                                                                                                               | Accepted                     | 2026-01-21 |
| [DR-0011: Observability Strategy](dr-0011-observability-strategy.md)                                                                                                              | Accepted                     | 2026-01-22 |
| [DR-0012: Thread Safety Strategy](dr-0012-thread-safety.md)                                                                                                                       | Accepted                     | 2026-01-21 |
| [DR-0013: Progressive Execution Plan Compilation](dr-0013-progressive-compilation.md)                                                                                             | Accepted                     | 2026-01-21 |
| [DR-0014: Synchronous Parallel Dependency Resolution](dr-0014-parallel-resolution.md)                                                                                             | Accepted                     | 2026-01-21 |
| [DR-0015: Optional OpenTelemetry Integration](dr-0015-opentelemetry.md)                                                                                                           | Accepted                     | 2026-01-21 |
| [DR-0016: Cross-Injector Global Cache Strategy](dr-0016-global-cache.md)                                                                                                          | Accepted                     | 2026-01-21 |
| [DR-0017: Higher-Kinded Types Simulation](dr-0017-hkt-simulation.md)                                                                                                              | Accepted                     | 2026-01-21 |
| [DR-0018: Dependency Graph Export Format](dr-0018-graph-persistence.md)                                                                                                           | Accepted                     | 2026-01-21 |
| [DR-0019: Dependency Graph Visualization](dr-0019-visualization.md)                                                                                                               | Superseded by DR-0018        | 2026-01-21 |
| [DR-0020: Enterprise Architecture and Ecosystem Layout](dr-0020-enterprise-architecture.md)                                                                                       | Accepted                     | 2026-01-26 |
| [DR-0021: Configuration Adapter and Syntax Sugar Specification](dr-0021-config-dsl-syntax-sugar.md)                                                                               | Accepted                     | 2026-01-22 |
| [DR-0022: Operator Overloading and Algebraic Laws Specification](dr-0022-operator-overloading.md)                                                                                 | Accepted                     | 2026-01-23 |
| [DR-0023: Result Type Definition](dr-0023-result-type-definition.md)                                                                                                              | Accepted                     | 2026-01-26 |
| [DR-0024: Optional Result Combinator Extensions](dr-0024-result-extensions.md)                                                                                                    | Accepted                     | 2026-01-26 |
| [DR-0025: Optional Dependency Resolution Policy](dr-0025-optional-dependencies.md)                                                                                                | Accepted                     | 2026-01-24 |
| [DR-0026: Serde Serialization Strategy](dr-0026-serialization-strategy.md)                                                                                                        | Accepted                     | 2026-01-24 |
| [DR-0027: Hook Contracts and Event Taxonomy](dr-0027-hook-contracts.md)                                                                                                           | Accepted                     | 2026-01-26 |
| [DR-0028: Exception vs Result Error Channel Policy](dr-0028-error-channel-policy.md)                                                                                              | Accepted                     | 2026-01-26 |
| [DR-0029: MapBackend Strategy and Diagnostics](dr-0029-mapbackend-strategy.md)                                                                                                    | Accepted                     | 2026-01-26 |
| [DR-0030: Dependency Key Identity Policy](dr-0030-dependency-key-policy.md)                                                                                                       | Accepted                     | 2026-01-26 |
| [DR-0031: No-Facade Field Capability Absorption](dr-0031-field-capability-absorption.md)                                                                                          | Accepted                     | 2026-01-26 |
| [DR-0032: Python Runtime Boundary](dr-0032-python-portability-boundary.md)                                                                                                        | Accepted                     | 2026-01-26 |
| [DR-0033: Dependency Cycle Policy](dr-0033-dependency-cycle-policy.md)                                                                                                            | Accepted                     | 2026-01-26 |
| [DR-0034: Pipeline DSL Extension Contract](dr-0034-pipeline-dsl-specification.md)                                                                                                 | Accepted                     | 2026-01-26 |
| [DR-0035: Orchestration Adapter Contract](dr-0035-orchestration-adapter-contract.md)                                                                                              | Accepted                     | 2026-01-26 |
| [DR-0036: Resource Limits and Safety Boundaries Placement](dr-0036-resource-limits-placement.md)                                                                                  | Accepted                     | 2026-02-19 |
| [DR-0037: Unified IR Foundation and Audit Envelope](dr-0037-ir-foundation-and-audit-envelope.md)                                                                                  | Accepted                     | 2026-02-26 |
| [DR-0038: Repo Ontology and Projection Control Plane](dr-0038-repo-ontology-and-projection-control-plane.md)                                                                      | Superseded by DR-0049        | 2026-03-26 |
| [DR-0039: Unified Subject-Transition Kernel and Docker-First Local Persistence](dr-0039-unified-subject-transition-kernel-and-docker-first-local-persistence.md)                  | Superseded by DR-0049        | 2026-04-07 |
| [DR-0040: Package Topology and Canonical Host Convergence](dr-0040-package-topology-and-canonical-host-convergence.md)                                                            | Accepted                     | 2026-04-11 |
| [DR-0041: MECE Package Ontology and Extension Modes](dr-0041-mece-package-ontology-and-extension-modes.md)                                                                        | Accepted                     | 2026-04-11 |
| [DR-0042: OpenSpec Governance](dr-0042-open-spec-governance.md)                                                                                                                   | Superseded by DR-0049        | 2026-03-08 |
| [DR-0043: Architecture Tooling Baseline (LikeC4)](dr-0043-architecture-tooling-likec4.md)                                                                                         | Superseded by DR-0049        | 2026-03-08 |
| [DR-0044: Python Architecture Checks](dr-0044-architecture-checks-python.md)                                                                                                      | Accepted                     | 2026-03-08 |
| [DR-0045: OpenSpec-Only SDD Toolchain](dr-0045-openspec-only-sdd-toolchain.md)                                                                                                    | Superseded by DR-0049        | 2026-03-21 |
| [DR-0046: Worktree-First Local Collaboration and GitLab Projection](dr-0046-worktree-first-local-collaboration-and-gitlab-projection.md)                                          | Superseded by DR-0049        | 2026-04-07 |
| [DR-0047: Whole-Repo Structural Compression and Reuse-First Execution](dr-0047-whole-repo-structural-compression-and-reuse-first-execution.md)                                    | Superseded by DR-0049        | 2026-04-18 |
| [DR-0048: Single Command Plane and Directive-Driven Convergence](dr-0048-single-command-plane-and-directive-driven-convergence.md)                                                | Superseded by DR-0049        | 2026-04-21 |
| [DR-0049: Repository Governance by ETHOS](dr-0049-repository-governance-by-ethos.md)                                                                                              | Accepted                     | 2026-11-14 |
| [DR-0050: Data Platform Companion Services](dr-0050-data-platform-companion-services.md)                                                                                          | Accepted                     | 2026-11-15 |
| [DR-0051: The Kit Describes Data and Does Not Enforce Access](dr-0051-the-kit-describes-data-and-does-not-enforce-access.md)                                                      | Accepted, updated by DR-0066 | 2026-11-15 |
| [DR-0052: The Repository May Be Published to a Public Forge](dr-0052-publication-to-a-public-forge.md)                                                                            | Superseded by DR-0054        | 2026-12-03 |
| [DR-0053: Lakehouse Phase 1 Is Accepted Without a Rerun](dr-0053-lakehouse-phase-one-accepted-without-a-rerun.md)                                                                 | Accepted                     | 2026-12-15 |
| [DR-0054: The Repository Is Public on GitHub, With Its Whole History](dr-0054-the-repository-is-public-on-github.md)                                                              | Accepted                     | 2026-12-16 |
| [DR-0055: Architecture Tooling Baseline (Structurizr)](dr-0055-architecture-tooling-structurizr.md)                                                                               | Superseded by DR-0043        | 2026-03-08 |
| [DR-0056: Historical SDD Tooling Selection](dr-0056-superseded-sdd-tooling-selection.md)                                                                                          | Superseded by DR-0045        | 2026-02-23 |
| [DR-0057: Enterprise Agentic Control Plane](dr-0057-enterprise-agentic-control-plane.md)                                                                                          | Superseded by DR-0046        | 2026-03-08 |
| [DR-0058: Provider Boundary and Single-Master Enforcement](dr-0058-provider-boundary-and-single-master-enforcement.md)                                                            | Superseded by DR-0046        | 2026-03-08 |
| [DR-0059: The Open-Format Lake as Historical Authority, With a Rebuildable DolphinDB Projection](dr-0059-dolphindb-ducklake-fusion.md)                                            | Accepted, updated by DR-0082 | 2026-12-18 |
| [DR-0060: DolphinDB as the Primary Warehouse and Compute Hub, With DuckLake as the Open Lakehouse](dr-0060-dolphindb-primary-lakehouse.md)                                        | Accepted, updated by DR-0086 | 2026-12-19 |
| [DR-0061: ClickHouse as the Same-Gates Fallback for the OLAP Layer](dr-0061-clickhouse-olap-fallback.md)                                                                          | Accepted, updated by DR-0064 | 2026-12-19 |
| [DR-0062: ClickHouse Fallback Gates Measured on Loopback](dr-0062-clickhouse-gate-measurement.md)                                                                                 | Accepted, updated by DR-0063 | 2026-12-20 |
| [DR-0063: Arrow Through DuckDB Is the DuckLake Bridge to ClickHouse](dr-0063-ducklake-bridge-arrow-through-duckdb.md)                                                             | Accepted                     | 2026-12-20 |
| [DR-0064: ClickHouse as a Primary Warehouse Candidate When DolphinDB Is Not Used](dr-0064-clickhouse-primary-warehouse-candidate.md)                                              | Accepted, updated by DR-0082 | 2026-12-20 |
| [DR-0065: DolphinDB Gates Measured on Loopback](dr-0065-dolphindb-gate-measurement.md)                                                                                            | Accepted                     | 2026-12-21 |
| [DR-0066: Policy List, Minimal Gateway, Controlled Writer and the Audit Record](dr-0066-policy-list-gateway-and-controlled-writer.md)                                             | Accepted                     | 2026-12-22 |
| [DR-0067: The DuckLake Catalog Authorization Boundary Measured on Postgres](dr-0067-lake-catalog-authorization-gate.md)                                                           | Accepted                     | 2026-12-24 |
| [DR-0068: DuckLake Catalog Scale Measured Beyond 5000 Tables and 10000 Snapshots](dr-0068-lake-scale-gate.md)                                                                     | Accepted                     | 2026-12-25 |
| [DR-0069: DuckLake Catalog Scale Measured at One Million Snapshots](dr-0069-lake-million-snapshots.md)                                                                            | Accepted                     | 2026-12-25 |
| [DR-0070: The DuckLake Object-Storage Prefix Isolation Boundary Measured on MinIO](dr-0070-lake-prefix-isolation-gate.md)                                                         | Accepted                     | 2026-12-25 |
| [DR-0071: The DuckLake Cross-Host Object-Storage Latency Measured Across a VM Bridge](dr-0071-lake-cross-host-latency-gate.md)                                                    | Accepted                     | 2026-12-25 |
| [DR-0072: DolphinDB Arrow Pull Beyond Loopback Measured Across the VM Bridge](dr-0072-lake-arrow-beyond-loopback-gate.md)                                                         | Accepted                     | 2026-12-25 |
| [DR-0073: The DolphinDB Arrow Upload Beyond Loopback Measured Across a VM Bridge](dr-0073-dolphindb-arrow-upload-xhost-gate.md)                                                   | Accepted                     | 2026-12-25 |
| [DR-0074: What the Postgres DuckLake Catalog Can Enforce for Row and Column Grants](dr-0074-lake-catalog-grant-boundary.md)                                                       | Accepted                     | 2026-12-25 |
| [DR-0075: DolphinDB Row, Column and Purpose Grants Measured on Loopback](dr-0075-dolphindb-row-column-grants-gate.md)                                                             | Accepted                     | 2026-12-25 |
| [DR-0076: O3 Answered and Short-Lived Credentials, Audit and Multi-Engine Writes Measured](dr-0076-dolphindb-o3-capability-gate.md)                                               | Accepted, updated by DR-0077 | 2026-12-26 |
| [DR-0077: DolphinDB Access Tokens on 3.00.6.4 and the Community and Enterprise Licence Limits](dr-0077-dolphindb-token-and-licence-followup.md)                                   | Accepted                     | 2026-12-26 |
| [DR-0078: Service Window and Reproducibility Horizon Answered, With the DolphinDB Storage and Query Strategy by Data Category](dr-0078-dolphindb-storage-query-strategy.md)       | Accepted, updated by DR-0082 | 2026-12-26 |
| [DR-0079: DolphinDB Cold Volume (Tiered Storage) Measured on 3.00.6](dr-0079-dolphindb-cold-volume-gate.md)                                                                       | Accepted                     | 2026-12-26 |
| [DR-0080: DolphinDB HA Stream Table Mechanism, the OSS Cold Volume Status and the Remaining Unproven Items](dr-0080-dolphindb-ha-stream-and-unproven-items.md)                    | Accepted, updated by DR-0082 | 2026-12-26 |
| [DR-0081: DolphinDB S3 Cold Volume (Tiered Storage) Measured on MinIO Over Loopback](dr-0081-dolphindb-s3-cold-volume-gate.md)                                                    | Accepted, updated by DR-0082 | 2026-12-26 |
| [DR-0082: Owner Answers on the DolphinDB Licence, Time Contract, Governance and Remaining Open Items](dr-0082-dolphindb-owner-answers.md)                                         | Accepted, updated by DR-0087 | 2026-12-26 |
| [DR-0083: The DolphinDB Automatic Tiered-Storage Check Not Observed in 80 Minutes on 3.00.6](dr-0083-dolphindb-tiered-auto-check.md)                                              | Accepted                     | 2026-12-26 |
| [DR-0084: DolphinDB S3 Cold Volume Beyond Loopback Measured Across a VM Bridge](dr-0084-dolphindb-s3-cold-volume-xhost-gate.md)                                                   | Accepted                     | 2026-12-26 |
| [DR-0085: The DolphinDB Automatic Tiered-Storage Check Not Observed in Cluster Mode in 80 Minutes](dr-0085-dolphindb-tiered-cluster-check.md)                                     | Accepted                     | 2026-12-27 |
| [DR-0086: The DolphinDB Automatic Tiered-Storage Check Still Not Observed in 125 Minutes Across Two Hour Boundaries in Cluster Mode](dr-0086-dolphindb-tiered-auto-check-125m.md) | Accepted                     | 2026-12-27 |
| [DR-0087: Zitadel as the First-Phase OIDC Provider and the First-Phase Multi-Team Isolation Model](dr-0087-zitadel-oidc-multi-team.md)                                            | Accepted, updated by DR-0088, DR-0089 | 2026-12-27 |
| [DR-0088: Zitadel Organizations, User Metadata and Actions v2 Claim Mapping Measured](dr-0088-zitadel-organizations-and-claims.md)                                                | Accepted                     | 2026-12-27 |
| [DR-0089: A Thin WSGI Bridge Makes DolphinDB Client-Credentials Login Work Against Zitadel](dr-0089-dolphindb-oauth-bridge.md) | Accepted                     | 2026-12-27 |

Accepted: in force. Superseded: a later record replaced it whole. Deprecated: no longer in force, with no successor. Rejected: a ruling not to adopt, in force. A record that updates another replaces or adds to a marked part of it.
