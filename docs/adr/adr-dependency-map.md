---
Status: stable
Date: 2026-04-14
---

# ADR Dependency Map

- **Status**: Active
- **Last Updated**: 2026-05-12
- **Reference map**: [ADR Index](adr-index.md)

---

## Purpose

This map lists ADR-to-ADR references for impact analysis. It is a navigation aid, not a replacement
for SSOT decisions inside each ADR.

---

## Notes

- References are extracted from ADR text by ADR ID mentions.
- A reference is not always a hard dependency; confirm in each ADR's Constraints and Ops Notes.
- This map is updated when ADRs are added, merged, or superseded.

---

## Implementation Gates (post-acceptance)

- ADR-034: determinism tests (spec build/compile) + policy registry
  ([`di_effect_data/pkgdata/policy/registry.toml`][ref-1]) lint passes.
- ADR-035: parity tests (at least one orchestrator) + deterministic export ordering tests + policy
  registry ([`di_effect_data/pkgdata/policy/registry.toml`][ref-2]) lint passes.

---

## Reference Map

By ADR:

<!-- decision-dependency-map:begin -->

| ADR                                                                                                 | References (ADR IDs)                                                                              | Impact                                                                                                                                                                      |
| --------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [ADR-001](accepted/adr-001-immutability.md)                                                         | ADR-012, ADR-013, ADR-016, ADR-023, ADR-029, ADR-032                                              | Architecture authority coordinates di-effect-core / Core with ADR-012, ADR-013, ADR-016, ADR-023, ADR-029, ADR-032.                                                         |
| [ADR-002](accepted/adr-002-effect-five-layer.md)                                                    | ADR-001, ADR-003, ADR-004, ADR-005, ADR-009, ADR-011, ADR-013, ADR-022, ADR-023, ADR-027          | Architecture authority coordinates di-effect-core / Core with ADR-001, ADR-003, ADR-004, ADR-005, ADR-009, ADR-011, ADR-013, ADR-022, ADR-023, ADR-027.                     |
| [ADR-003](accepted/adr-003-effect-standardization.md)                                               | ADR-002, ADR-009, ADR-017, ADR-023, ADR-027                                                       | Architecture authority coordinates di-effect-core / Core with ADR-002, ADR-009, ADR-017, ADR-023, ADR-027.                                                                  |
| [ADR-004](accepted/adr-004-di-run-return.md)                                                        | ADR-002, ADR-007, ADR-009, ADR-011, ADR-023, ADR-028                                              | Architecture authority coordinates di-effect-core / Core with ADR-002, ADR-007, ADR-009, ADR-011, ADR-023, ADR-028.                                                         |
| [ADR-005](accepted/adr-005-scope-abstraction.md)                                                    | ADR-001, ADR-008, ADR-012, ADR-029, ADR-032                                                       | Architecture authority coordinates di-effect-core / Core with ADR-001, ADR-008, ADR-012, ADR-029, ADR-032.                                                                  |
| [ADR-006](accepted/adr-006-constructor-injection.md)                                                | ADR-001, ADR-005, ADR-009                                                                         | Architecture authority coordinates di-effect-core / Core with ADR-001, ADR-005, ADR-009.                                                                                    |
| [ADR-007](accepted/adr-007-exceptions-implementation.md)                                            | ADR-004, ADR-011, ADR-023, ADR-027, ADR-028                                                       | Architecture authority coordinates di-effect-core / Core with ADR-004, ADR-011, ADR-023, ADR-027, ADR-028.                                                                  |
| [ADR-008](accepted/adr-008-backports-integration.md)                                                | ADR-032                                                                                           | Architecture authority coordinates di-effect-core / Python runtime with ADR-032.                                                                                            |
| [ADR-009](accepted/adr-009-type-variable-management.md)                                             | ADR-008, ADR-023, ADR-030                                                                         | Architecture authority coordinates di-effect-core / Core / type system with ADR-008, ADR-023, ADR-030.                                                                      |
| [ADR-010](accepted/adr-010-async-processing.md)                                                     | ADR-008, ADR-009, ADR-012, ADR-013, ADR-029                                                       | Architecture authority coordinates di-effect-core / Core with ADR-008, ADR-009, ADR-012, ADR-013, ADR-029.                                                                  |
| [ADR-011](accepted/adr-011-observability-strategy.md)                                               | ADR-015, ADR-026, ADR-027                                                                         | Architecture authority coordinates di-effect-core / Core with ADR-015, ADR-026, ADR-027.                                                                                    |
| [ADR-012](accepted/adr-012-thread-safety.md)                                                        | ADR-001, ADR-005, ADR-029                                                                         | Architecture authority coordinates di-effect-core / Core with ADR-001, ADR-005, ADR-029.                                                                                    |
| [ADR-013](accepted/adr-013-progressive-compilation.md)                                              | ADR-001, ADR-005, ADR-008, ADR-016, ADR-032                                                       | Architecture authority coordinates di-effect-core / Core with ADR-001, ADR-005, ADR-008, ADR-016, ADR-032.                                                                  |
| [ADR-014](accepted/adr-014-parallel-resolution.md)                                                  | ADR-010, ADR-012                                                                                  | Architecture authority coordinates di-effect-core / Core with ADR-010, ADR-012.                                                                                             |
| [ADR-015](accepted/adr-015-opentelemetry.md)                                                        | ADR-011, ADR-020, ADR-027                                                                         | Architecture authority coordinates di-effect-observability / Module with ADR-011, ADR-020, ADR-027.                                                                         |
| [ADR-016](accepted/adr-016-global-cache.md)                                                         | ADR-005, ADR-013                                                                                  | Architecture authority coordinates di-effect-core / Core with ADR-005, ADR-013.                                                                                             |
| [ADR-017](accepted/adr-017-hkt-simulation.md)                                                       | ADR-002, ADR-003, ADR-009, ADR-023                                                                | Architecture authority coordinates di-effect-core / Core with ADR-002, ADR-003, ADR-009, ADR-023.                                                                           |
| [ADR-018](accepted/adr-018-graph-persistence.md)                                                    | ADR-001, ADR-005, ADR-011, ADR-019, ADR-030                                                       | Architecture authority coordinates di-effect-core / Module / graph export with ADR-001, ADR-005, ADR-011, ADR-019, ADR-030.                                                 |
| [ADR-019](archive/adr-019-visualization.md)                                                         | ADR-008, ADR-011, ADR-018                                                                         | Architecture authority coordinates di-effect-core / Module / graph tooling with ADR-008, ADR-011, ADR-018.                                                                  |
| [ADR-020](accepted/adr-020-enterprise-architecture.md)                                              | ADR-002, ADR-011, ADR-015, ADR-025, ADR-027, ADR-032                                              | Architecture authority coordinates di-effect-core / Global / ecosystem with ADR-002, ADR-011, ADR-015, ADR-025, ADR-027, ADR-032.                                           |
| [ADR-021](accepted/adr-021-config-dsl-syntax-sugar.md)                                              | ADR-002, ADR-007, ADR-011, ADR-017, ADR-022, ADR-026, ADR-028                                     | Architecture authority coordinates di-effect-core / Module / configuration with ADR-002, ADR-007, ADR-011, ADR-017, ADR-022, ADR-026, ADR-028.                              |
| [ADR-022](accepted/adr-022-operator-overloading.md)                                                 | ADR-002, ADR-003, ADR-009, ADR-012, ADR-021, ADR-023                                              | Architecture authority coordinates di-effect-core / Core with ADR-002, ADR-003, ADR-009, ADR-012, ADR-021, ADR-023.                                                         |
| [ADR-023](accepted/adr-023-result-type-definition.md)                                               | ADR-001, ADR-009, ADR-024, ADR-026, ADR-028                                                       | Architecture authority coordinates Core (di-effect-core) with ADR-001, ADR-009, ADR-024, ADR-026, ADR-028.                                                                  |
| [ADR-024](accepted/adr-024-result-extensions.md)                                                    | ADR-009, ADR-023                                                                                  | Architecture authority coordinates di-effect-core / Modules / with ADR-009, ADR-023.                                                                                        |
| [ADR-025](accepted/adr-025-optional-dependencies.md)                                                | ADR-007, ADR-008, ADR-011, ADR-020, ADR-027, ADR-028, ADR-030, ADR-032                            | Architecture authority coordinates di-effect-core / Module / optional with ADR-007, ADR-008, ADR-011, ADR-020, ADR-027, ADR-028, ADR-030, ADR-032.                          |
| [ADR-026](accepted/adr-026-serialization-strategy.md)                                               | ADR-011, ADR-023, ADR-025, ADR-027                                                                | Architecture authority coordinates di-effect-core / Module / serde with ADR-011, ADR-023, ADR-025, ADR-027.                                                                 |
| [ADR-027](accepted/adr-027-hook-contracts.md)                                                       | ADR-011, ADR-015, ADR-025, ADR-026, ADR-028                                                       | Architecture authority coordinates di-effect-core / Core / hooks with ADR-011, ADR-015, ADR-025, ADR-026, ADR-028.                                                          |
| [ADR-028](accepted/adr-028-error-channel-policy.md)                                                 | ADR-004, ADR-007, ADR-021, ADR-023, ADR-025, ADR-026, ADR-027                                     | Architecture authority coordinates di-effect-core / Core / error boundary with ADR-004, ADR-007, ADR-021, ADR-023, ADR-025, ADR-026, ADR-027.                               |
| [ADR-029](accepted/adr-029-mapbackend-strategy.md)                                                  | ADR-001, ADR-011, ADR-012, ADR-027, ADR-032                                                       | Architecture authority coordinates di-effect-core / Core / map_backend with ADR-001, ADR-011, ADR-012, ADR-027, ADR-032.                                                    |
| [ADR-030](accepted/adr-030-dependency-key-policy.md)                                                | ADR-001, ADR-005, ADR-007, ADR-009, ADR-018, ADR-028, ADR-031                                     | Architecture authority coordinates di-effect-core / Core / dependency with ADR-001, ADR-005, ADR-007, ADR-009, ADR-018, ADR-028, ADR-031.                                   |
| [ADR-031](accepted/adr-031-field-capability-absorption.md)                                          | ADR-001, ADR-018, ADR-020, ADR-023, ADR-027, ADR-028, ADR-030                                     | Architecture authority coordinates di-effect-core / Core / capability with ADR-001, ADR-018, ADR-020, ADR-023, ADR-027, ADR-028, ADR-030.                                   |
| [ADR-032](accepted/adr-032-python-portability-boundary.md)                                          | -                                                                                                 | Architecture authority owns di-effect-core / Global / Python runtime without same-family dependency.                                                                        |
| [ADR-033](accepted/adr-033-dependency-cycle-policy.md)                                              | ADR-001, ADR-007, ADR-008, ADR-028, ADR-030                                                       | Architecture authority coordinates di-effect-core / Core / dependency graph with ADR-001, ADR-007, ADR-008, ADR-028, ADR-030.                                               |
| [ADR-034](accepted/adr-034-pipeline-dsl-specification.md)                                           | ADR-002, ADR-020, ADR-021, ADR-023, ADR-028, ADR-030, ADR-035                                     | Architecture authority coordinates di-effect-data / Module / pipeline DSL with ADR-002, ADR-020, ADR-021, ADR-023, ADR-028, ADR-030, ADR-035.                               |
| [ADR-035](accepted/adr-035-orchestration-adapter-contract.md)                                       | ADR-002, ADR-020, ADR-021, ADR-023, ADR-025, ADR-027, ADR-028, ADR-030, ADR-034, ADR-039, ADR-041 | Architecture authority coordinates di-effect-orchestration / Module with ADR-002, ADR-020, ADR-021, ADR-023, ADR-025, ADR-027, ADR-028, ADR-030, ADR-034, ADR-039, ADR-041. |
| [ADR-036](accepted/adr-036-resource-limits-placement.md)                                            | ADR-011, ADR-020, ADR-025, ADR-027, ADR-028                                                       | Architecture authority coordinates di-effect-core / Architecture / package with ADR-011, ADR-020, ADR-025, ADR-027, ADR-028.                                                |
| [ADR-037](accepted/adr-037-ir-foundation-and-audit-envelope.md)                                     | ADR-002, ADR-023, ADR-027, ADR-028, ADR-034, ADR-035                                              | Architecture authority coordinates di-effect-data / Extension / IR + with ADR-002, ADR-023, ADR-027, ADR-028, ADR-034, ADR-035.                                             |
| [ADR-038](accepted/adr-038-repo-ontology-and-projection-control-plane.md)                           | ADR-002, ADR-020                                                                                  | Architecture authority coordinates di-effect / Global / Repository Architecture with ADR-002, ADR-020.                                                                      |
| [ADR-039](accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md) | ADR-002, ADR-038                                                                                  | Architecture authority coordinates di-effect / Global / Repository Kernel with ADR-002, ADR-038.                                                                            |
| [ADR-040](accepted/adr-040-package-topology-and-canonical-host-convergence.md)                      | ADR-020, ADR-039, ADR-041                                                                         | Architecture authority coordinates di-effect / Global / Package Topology with ADR-020, ADR-039, ADR-041.                                                                    |
| [ADR-041](accepted/adr-041-mece-package-ontology-and-extension-modes.md)                            | ADR-020, ADR-038, ADR-039, ADR-040                                                                | Architecture authority coordinates di-effect / Global / Package Ontology with ADR-020, ADR-038, ADR-039, ADR-040.                                                           |

<!-- decision-dependency-map:end -->

[ref-1]: ../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml
[ref-2]: ../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml
