# REGISTRY - Document Registry (SSOT)

- **Last Updated**: 2026-04-17
- **Status**: Active
- **Role**: SSOT registry view
- **Owner**: Architecture Committee
- **Reference map**: [SSOT Index](../README.md)

## Purpose

> **Section Goal**: Provide a single human-readable registry view for SSOT docs.

The canonical machine-readable source of truth is [`docs/_meta/registry.toml`](../_meta/registry.toml).
`REGISTRY.md` is a derived view generated from that registry and must not be edited by hand.

---

## Doc ID Scheme

> **Section Goal**: Define stable identifiers that do not change on rename.

| Code     | Domain                        | Example            | Notes                             |
| -------- | ----------------------------- | ------------------ | --------------------------------- |
| ROOT     | Repository Root               | `DOC-ROOT-001`     | Path/domain mapping from taxonomy |
| ARCH     | Architecture                  | `DOC-ARCH-001`     | Path/domain mapping from taxonomy |
| ADR      | Architecture Decision Records | `DOC-ADR-001`      | Path/domain mapping from taxonomy |
| DEC      | Tool & Process Decisions      | `DOC-DEC-001`      | Path/domain mapping from taxonomy |
| GUIDE    | Guides                        | `DOC-GUIDE-001`    | Path/domain mapping from taxonomy |
| DATA     | Data Platform Guides          | `DOC-DATA-001`     | Path/domain mapping from taxonomy |
| PLAN     | Planning                      | `DOC-PLAN-001`     | Path/domain mapping from taxonomy |
| OPS      | Operations                    | `DOC-OPS-001`      | Path/domain mapping from taxonomy |
| ONBOARD  | Onboarding                    | `DOC-ONBOARD-001`  | Path/domain mapping from taxonomy |
| RESEARCH | Research                      | `DOC-RESEARCH-001` | Path/domain mapping from taxonomy |
| PORTAL   | Portal                        | `DOC-PORTAL-001`   | Path/domain mapping from taxonomy |
| API      | API Reference                 | `DOC-API-001`      | Path/domain mapping from taxonomy |
| RULES    | Rules & Governance            | `DOC-RULES-001`    | Path/domain mapping from taxonomy |
| SKILLS   | Agent Skills                  | `DOC-SKILLS-001`   | Path/domain mapping from taxonomy |
| OPENSPEC | OpenSpec Artifacts            | `DOC-OPENSPEC-001` | Path/domain mapping from taxonomy |
| PKG      | Package Docs                  | `DOC-PKG-001`      | Path/domain mapping from taxonomy |

Rules:

- Doc IDs are stable; never reuse or renumber them.
- File names may change, but Doc IDs remain fixed.
- Update the TOML registry and regenerate this view instead of editing tables manually.

---

## Domain Map (Path Prefixes)

> **Section Goal**: Provide a single SSOT map from path prefixes to domains.

| Code     | Path Prefix           | Example                                                                 |
| -------- | --------------------- | ----------------------------------------------------------------------- |
| ROOT     | (root)                | [`README.md`](../README.md)                                             |
| ARCH     | architecture/         | [`architecture/README.md`](../architecture/README.md)                   |
| ADR      | adr/                  | [`adr/README.md`](../adr/README.md)                                     |
| DEC      | dec/                  | [`dec/README.md`](../dec/README.md)                                     |
| GUIDE    | guides/               | [`guides/README.md`](../guides/README.md)                               |
| DATA     | guides/data-platform/ | [`guides/data-platform/README.md`](../guides/data-platform/README.md)   |
| PLAN     | planning/             | [`planning/README.md`](../planning/README.md)                           |
| OPS      | operations/           | [`operations/agentic-workspace.md`](../operations/agentic-workspace.md) |
| ONBOARD  | onboarding/           | [`onboarding/contributing.md`](../onboarding/contributing.md)           |
| RESEARCH | studies/              | [`studies/README.md`](../studies/README.md)                             |
| PORTAL   | portal/               | [`portal/README.md`](../portal/README.md)                               |
| API      | api/                  |                                                                         |
| RULES    | rules/                |                                                                         |
| SKILLS   | skills/               |                                                                         |
| OPENSPEC | openspec/             |                                                                         |
| PKG      | packages/             |                                                                         |

Rules:

- Longest prefix wins when multiple prefixes match.
- Domain ownership and prefixes are defined in [`docs/_meta/taxonomy.toml`](../_meta/taxonomy.toml).

---

## Governance

> **Section Goal**: Enforce SSOT, MECE, and deterministic updates.

- Every active managed document in the governed docs surface must appear in the TOML registry.
- Index files are views; they must not introduce new sources of truth.
- Prefer linking to canonical files; use [`docs/_meta/redirects.toml`](../_meta/redirects.toml) for migration compatibility.
- Status values in this view are derived from the canonical registry records.

---

## Registry

### Repository Root

| Doc ID       | Path                                                                                    | Role  | Status | Notes                                                                        |
| ------------ | --------------------------------------------------------------------------------------- | ----- | ------ | ---------------------------------------------------------------------------- |
| DOC-ROOT-329 | [`README.md`](../README.md)                                                             | Index | Active |                                                                              |
| DOC-ROOT-331 | [`_generated/governance_mapping.md`](../_generated/governance_mapping.md)               | Spec  | Active | Generated projection; canonical truth remains in source registries and SSOT. |
| DOC-ROOT-328 | [`_generated/quality_tooling_inventory.md`](../_generated/quality_tooling_inventory.md) | Spec  | Active | Generated projection; canonical truth remains in source registries and SSOT. |
| DOC-ROOT-332 | [`_generated/repo_ontology_summary.md`](../_generated/repo_ontology_summary.md)         | Spec  | Active | Generated projection; canonical truth remains in source registries and SSOT. |
| DOC-ROOT-330 | [`_meta/health-report.md`](../_meta/health-report.md)                                   | Spec  | Active | Generated health projection; not a canonical owner surface.                  |
| DOC-ROOT-072 | [`zones/README.md`](../zones/README.md)                                                 | Index | Active |                                                                              |

### Architecture

| Doc ID       | Path                                                                                                                                                                            | Role  | Status | Notes |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----- | ------ | ----- |
| DOC-ARCH-058 | [`architecture/README.md`](../architecture/README.md)                                                                                                                           | Index | Active |       |
| DOC-ARCH-055 | [`architecture/architecture-layers.md`](../architecture/architecture-layers.md)                                                                                                 | Spec  | Active |       |
| DOC-ARCH-041 | [`architecture/architecture-layers/architecture-overview.md`](../architecture/architecture-layers/architecture-overview.md)                                                     | Spec  | Active |       |
| DOC-ARCH-043 | [`architecture/architecture-layers/concurrency-model.md`](../architecture/architecture-layers/concurrency-model.md)                                                             | Spec  | Active |       |
| DOC-ARCH-044 | [`architecture/architecture-layers/core-components.md`](../architecture/architecture-layers/core-components.md)                                                                 | Spec  | Active |       |
| DOC-ARCH-045 | [`architecture/architecture-layers/data-flow-and-dsl.md`](../architecture/architecture-layers/data-flow-and-dsl.md)                                                             | Spec  | Active |       |
| DOC-ARCH-042 | [`architecture/architecture-layers/five-layer-architecture.md`](../architecture/architecture-layers/five-layer-architecture.md)                                                 | Spec  | Active |       |
| DOC-ARCH-046 | [`architecture/architecture-layers/module-dependencies-and-extensions.md`](../architecture/architecture-layers/module-dependencies-and-extensions.md)                           | Spec  | Active |       |
| DOC-ARCH-053 | [`architecture/framework-overview-foundations-and-concepts.md`](../architecture/framework-overview-foundations-and-concepts.md)                                                 | Spec  | Active |       |
| DOC-ARCH-054 | [`architecture/framework-overview-quick-start-and-api-reference.md`](../architecture/framework-overview-quick-start-and-api-reference.md)                                       | Spec  | Active |       |
| DOC-ARCH-051 | [`architecture/framework-overview-quick-start-and-examples.md`](../architecture/framework-overview-quick-start-and-examples.md)                                                 | Spec  | Active |       |
| DOC-ARCH-026 | [`architecture/framework-overview.md`](../architecture/framework-overview.md)                                                                                                   | Spec  | Active |       |
| DOC-ARCH-056 | [`architecture/implementation-reference.md`](../architecture/implementation-reference.md)                                                                                       | Spec  | Active |       |
| DOC-ARCH-032 | [`architecture/implementation-reference/core-type-implementation-appendix.md`](../architecture/implementation-reference/core-type-implementation-appendix.md)                   | Spec  | Active |       |
| DOC-ARCH-027 | [`architecture/implementation-reference/core-type-implementation.md`](../architecture/implementation-reference/core-type-implementation.md)                                     | Spec  | Active |       |
| DOC-ARCH-028 | [`architecture/implementation-reference/dependency-injection-system-implementation.md`](../architecture/implementation-reference/dependency-injection-system-implementation.md) | Spec  | Active |       |
| DOC-ARCH-030 | [`architecture/implementation-reference/hooks-and-plugin-system.md`](../architecture/implementation-reference/hooks-and-plugin-system.md)                                       | Spec  | Active |       |
| DOC-ARCH-031 | [`architecture/implementation-reference/testing-and-acceptance-standards.md`](../architecture/implementation-reference/testing-and-acceptance-standards.md)                     | Spec  | Active |       |
| DOC-ARCH-029 | [`architecture/implementation-reference/utility-implementations.md`](../architecture/implementation-reference/utility-implementations.md)                                       | Spec  | Active |       |
| DOC-ARCH-057 | [`architecture/implementation-roadmap.md`](../architecture/implementation-roadmap.md)                                                                                           | Spec  | Active |       |
| DOC-ARCH-036 | [`architecture/implementation-roadmap/observability-implementation-guide.md`](../architecture/implementation-roadmap/observability-implementation-guide.md)                     | Spec  | Active |       |
| DOC-ARCH-033 | [`architecture/implementation-roadmap/phase-1-mvp-implementation.md`](../architecture/implementation-roadmap/phase-1-mvp-implementation.md)                                     | Spec  | Active |       |
| DOC-ARCH-034 | [`architecture/implementation-roadmap/phase-2-core-features-implementation.md`](../architecture/implementation-roadmap/phase-2-core-features-implementation.md)                 | Spec  | Active |       |
| DOC-ARCH-035 | [`architecture/implementation-roadmap/phase-3-advanced-features-implementation.md`](../architecture/implementation-roadmap/phase-3-advanced-features-implementation.md)         | Spec  | Active |       |
| DOC-ARCH-038 | [`architecture/implementation-roadmap/phase-4-production-ready-implementation.md`](../architecture/implementation-roadmap/phase-4-production-ready-implementation.md)           | Spec  | Active |       |
| DOC-ARCH-040 | [`architecture/implementation-roadmap/policy-engine.md`](../architecture/implementation-roadmap/policy-engine.md)                                                               | Spec  | Active |       |
| DOC-ARCH-037 | [`architecture/implementation-roadmap/type-system-implementation-guide.md`](../architecture/implementation-roadmap/type-system-implementation-guide.md)                         | Spec  | Active |       |
| DOC-ARCH-039 | [`architecture/implementation-roadmap/unified-optimization-strategy.md`](../architecture/implementation-roadmap/unified-optimization-strategy.md)                               | Spec  | Active |       |
| DOC-ARCH-052 | [`architecture/lifecycle-and-diagnostics-health-checks.md`](../architecture/lifecycle-and-diagnostics-health-checks.md)                                                         | Spec  | Active |       |
| DOC-ARCH-060 | [`architecture/lifecycle-and-diagnostics-runtime.md`](../architecture/lifecycle-and-diagnostics-runtime.md)                                                                     | Spec  | Active |       |
| DOC-ARCH-050 | [`architecture/lifecycle-and-diagnostics.md`](../architecture/lifecycle-and-diagnostics.md)                                                                                     | Spec  | Active |       |
| DOC-ARCH-059 | [`architecture/type-system.md`](../architecture/type-system.md)                                                                                                                 | Spec  | Active |       |
| DOC-ARCH-048 | [`architecture/type-system/computation-injector-and-supporting-types.md`](../architecture/type-system/computation-injector-and-supporting-types.md)                             | Spec  | Active |       |
| DOC-ARCH-049 | [`architecture/type-system/core-spec-and-generic-constraints.md`](../architecture/type-system/core-spec-and-generic-constraints.md)                                             | Spec  | Active |       |
| DOC-ARCH-047 | [`architecture/type-system/effect-and-monad-laws.md`](../architecture/type-system/effect-and-monad-laws.md)                                                                     | Spec  | Active |       |

### Architecture Decision Records

| Doc ID      | Path                                                                                                                                                                                                    | Role      | Status   | Notes                                |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------- | -------- | ------------------------------------ |
| DOC-ADR-042 | [`adr/README.md`](../adr/README.md)                                                                                                                                                                     | Index     | Active   |                                      |
| DOC-ADR-126 | [`adr/accepted/adr-001-immutability.md`](../adr/accepted/adr-001-immutability.md)                                                                                                                       | Spec      | Active   |                                      |
| DOC-ADR-125 | [`adr/accepted/adr-001-immutability/appendix.md`](../adr/accepted/adr-001-immutability/appendix.md)                                                                                                     | Spec      | Active   |                                      |
| DOC-ADR-002 | [`adr/accepted/adr-002-effect-five-layer.md`](../adr/accepted/adr-002-effect-five-layer.md)                                                                                                             | ADR       | Accepted |                                      |
| DOC-ADR-003 | [`adr/accepted/adr-003-effect-standardization.md`](../adr/accepted/adr-003-effect-standardization.md)                                                                                                   | ADR       | Accepted |                                      |
| DOC-ADR-004 | [`adr/accepted/adr-004-di-run-return.md`](../adr/accepted/adr-004-di-run-return.md)                                                                                                                     | ADR       | Accepted |                                      |
| DOC-ADR-005 | [`adr/accepted/adr-005-scope-abstraction.md`](../adr/accepted/adr-005-scope-abstraction.md)                                                                                                             | ADR       | Accepted |                                      |
| DOC-ADR-006 | [`adr/accepted/adr-006-constructor-injection.md`](../adr/accepted/adr-006-constructor-injection.md)                                                                                                     | ADR       | Accepted |                                      |
| DOC-ADR-007 | [`adr/accepted/adr-007-exceptions-implementation.md`](../adr/accepted/adr-007-exceptions-implementation.md)                                                                                             | ADR       | Accepted |                                      |
| DOC-ADR-008 | [`adr/accepted/adr-008-backports-integration.md`](../adr/accepted/adr-008-backports-integration.md)                                                                                                     | ADR       | Accepted |                                      |
| DOC-ADR-009 | [`adr/accepted/adr-009-type-variable-management.md`](../adr/accepted/adr-009-type-variable-management.md)                                                                                               | ADR       | Accepted |                                      |
| DOC-ADR-010 | [`adr/accepted/adr-010-async-processing.md`](../adr/accepted/adr-010-async-processing.md)                                                                                                               | ADR       | Accepted |                                      |
| DOC-ADR-011 | [`adr/accepted/adr-011-observability-strategy.md`](../adr/accepted/adr-011-observability-strategy.md)                                                                                                   | ADR       | Accepted |                                      |
| DOC-ADR-012 | [`adr/accepted/adr-012-thread-safety.md`](../adr/accepted/adr-012-thread-safety.md)                                                                                                                     | ADR       | Accepted |                                      |
| DOC-ADR-013 | [`adr/accepted/adr-013-progressive-compilation.md`](../adr/accepted/adr-013-progressive-compilation.md)                                                                                                 | ADR       | Accepted |                                      |
| DOC-ADR-014 | [`adr/accepted/adr-014-parallel-resolution.md`](../adr/accepted/adr-014-parallel-resolution.md)                                                                                                         | ADR       | Accepted |                                      |
| DOC-ADR-127 | [`adr/accepted/adr-015-opentelemetry.md`](../adr/accepted/adr-015-opentelemetry.md)                                                                                                                     | Spec      | Active   |                                      |
| DOC-ADR-016 | [`adr/accepted/adr-016-global-cache.md`](../adr/accepted/adr-016-global-cache.md)                                                                                                                       | ADR       | Accepted |                                      |
| DOC-ADR-017 | [`adr/accepted/adr-017-hkt-simulation.md`](../adr/accepted/adr-017-hkt-simulation.md)                                                                                                                   | ADR       | Accepted |                                      |
| DOC-ADR-018 | [`adr/accepted/adr-018-graph-persistence.md`](../adr/accepted/adr-018-graph-persistence.md)                                                                                                             | ADR       | Accepted |                                      |
| DOC-ADR-020 | [`adr/accepted/adr-020-enterprise-architecture.md`](../adr/accepted/adr-020-enterprise-architecture.md)                                                                                                 | ADR       | Accepted |                                      |
| DOC-ADR-021 | [`adr/accepted/adr-021-config-dsl-syntax-sugar.md`](../adr/accepted/adr-021-config-dsl-syntax-sugar.md)                                                                                                 | ADR       | Accepted |                                      |
| DOC-ADR-022 | [`adr/accepted/adr-022-operator-overloading.md`](../adr/accepted/adr-022-operator-overloading.md)                                                                                                       | ADR       | Accepted |                                      |
| DOC-ADR-023 | [`adr/accepted/adr-023-result-type-definition.md`](../adr/accepted/adr-023-result-type-definition.md)                                                                                                   | ADR       | Accepted |                                      |
| DOC-ADR-024 | [`adr/accepted/adr-024-result-extensions.md`](../adr/accepted/adr-024-result-extensions.md)                                                                                                             | ADR       | Accepted |                                      |
| DOC-ADR-128 | [`adr/accepted/adr-025-optional-dependencies.md`](../adr/accepted/adr-025-optional-dependencies.md)                                                                                                     | Spec      | Active   |                                      |
| DOC-ADR-026 | [`adr/accepted/adr-026-serialization-strategy.md`](../adr/accepted/adr-026-serialization-strategy.md)                                                                                                   | ADR       | Accepted |                                      |
| DOC-ADR-027 | [`adr/accepted/adr-027-hook-contracts.md`](../adr/accepted/adr-027-hook-contracts.md)                                                                                                                   | ADR       | Accepted |                                      |
| DOC-ADR-028 | [`adr/accepted/adr-028-error-channel-policy.md`](../adr/accepted/adr-028-error-channel-policy.md)                                                                                                       | ADR       | Accepted |                                      |
| DOC-ADR-029 | [`adr/accepted/adr-029-mapbackend-strategy.md`](../adr/accepted/adr-029-mapbackend-strategy.md)                                                                                                         | ADR       | Accepted |                                      |
| DOC-ADR-123 | [`adr/accepted/adr-029-mapbackend-strategy/appendix.md`](../adr/accepted/adr-029-mapbackend-strategy/appendix.md)                                                                                       | Spec      | Active   |                                      |
| DOC-ADR-030 | [`adr/accepted/adr-030-dependency-key-policy.md`](../adr/accepted/adr-030-dependency-key-policy.md)                                                                                                     | ADR       | Accepted |                                      |
| DOC-ADR-031 | [`adr/accepted/adr-031-field-capability-absorption.md`](../adr/accepted/adr-031-field-capability-absorption.md)                                                                                         | ADR       | Accepted |                                      |
| DOC-ADR-032 | [`adr/accepted/adr-032-compatibility-base-boundary.md`](../adr/accepted/adr-032-compatibility-base-boundary.md)                                                                                         | ADR       | Accepted |                                      |
| DOC-ADR-033 | [`adr/accepted/adr-033-dependency-cycle-policy.md`](../adr/accepted/adr-033-dependency-cycle-policy.md)                                                                                                 | ADR       | Accepted |                                      |
| DOC-ADR-034 | [`adr/accepted/adr-034-pipeline-dsl-specification.md`](../adr/accepted/adr-034-pipeline-dsl-specification.md)                                                                                           | ADR       | Accepted |                                      |
| DOC-ADR-035 | [`adr/accepted/adr-035-orchestration-adapter-contract.md`](../adr/accepted/adr-035-orchestration-adapter-contract.md)                                                                                   | ADR       | Accepted |                                      |
| DOC-ADR-036 | [`adr/accepted/adr-036-resource-limits-placement.md`](../adr/accepted/adr-036-resource-limits-placement.md)                                                                                             | ADR       | Accepted |                                      |
| DOC-ADR-037 | [`adr/accepted/adr-037-ir-foundation-and-audit-envelope.md`](../adr/accepted/adr-037-ir-foundation-and-audit-envelope.md)                                                                               | ADR       | Accepted |                                      |
| DOC-ADR-129 | [`adr/accepted/adr-038-repo-ontology-and-projection-control-plane.md`](../adr/accepted/adr-038-repo-ontology-and-projection-control-plane.md)                                                           | ADR       | Active   |                                      |
| DOC-ADR-130 | [`adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md`](../adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md)       | Spec      | Active   |                                      |
| DOC-ADR-132 | [`adr/accepted/adr-040-package-topology-and-canonical-host-convergence.md`](../adr/accepted/adr-040-package-topology-and-canonical-host-convergence.md)                                                 | Spec      | Active   |                                      |
| DOC-ADR-131 | [`adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md`](../adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md)                                                             | Spec      | Active   |                                      |
| DOC-ADR-043 | [`adr/adr-code-links.md`](../adr/adr-code-links.md)                                                                                                                                                     | Reference | Active   | ADR/code bidirectional link registry |
| DOC-ADR-039 | [`adr/adr-dependency-map.md`](../adr/adr-dependency-map.md)                                                                                                                                             | ADR       | Active   |                                      |
| DOC-ADR-040 | [`adr/adr-index.md`](../adr/adr-index.md)                                                                                                                                                               | ADR       | Active   |                                      |
| DOC-ADR-133 | [`adr/archive/adr-019-visualization.md`](../adr/archive/adr-019-visualization.md)                                                                                                                       | Spec      | Active   |                                      |
| DOC-ADR-038 | [`adr/reports/adr-audit-report.md`](../adr/reports/adr-audit-report.md)                                                                                                                                 | ADR       | Active   |                                      |
| DOC-ADR-085 | [`adr/reports/adr-audit-report/aar-001-executive-intent.md`](../adr/reports/adr-audit-report/aar-001-executive-intent.md)                                                                               | Appendix  | Active   |                                      |
| DOC-ADR-086 | [`adr/reports/adr-audit-report/aar-002-first-principles-frame.md`](../adr/reports/adr-audit-report/aar-002-first-principles-frame.md)                                                                   | Appendix  | Active   |                                      |
| DOC-ADR-087 | [`adr/reports/adr-audit-report/aar-003-hard-constraints-and-optimization-objectives.md`](../adr/reports/adr-audit-report/aar-003-hard-constraints-and-optimization-objectives.md)                       | Appendix  | Active   |                                      |
| DOC-ADR-088 | [`adr/reports/adr-audit-report/aar-004-decision-precedence.md`](../adr/reports/adr-audit-report/aar-004-decision-precedence.md)                                                                         | Appendix  | Active   |                                      |
| DOC-ADR-089 | [`adr/reports/adr-audit-report/aar-005-optimization-model.md`](../adr/reports/adr-audit-report/aar-005-optimization-model.md)                                                                           | Appendix  | Active   |                                      |
| DOC-ADR-090 | [`adr/reports/adr-audit-report/aar-006-non-goals.md`](../adr/reports/adr-audit-report/aar-006-non-goals.md)                                                                                             | Appendix  | Active   |                                      |
| DOC-ADR-091 | [`adr/reports/adr-audit-report/aar-007-scope-and-inputs.md`](../adr/reports/adr-audit-report/aar-007-scope-and-inputs.md)                                                                               | Appendix  | Active   |                                      |
| DOC-ADR-092 | [`adr/reports/adr-audit-report/aar-008-method-overview.md`](../adr/reports/adr-audit-report/aar-008-method-overview.md)                                                                                 | Appendix  | Active   |                                      |
| DOC-ADR-093 | [`adr/reports/adr-audit-report/aar-009-analysis-trace-evidence-walkthrough.md`](../adr/reports/adr-audit-report/aar-009-analysis-trace-evidence-walkthrough.md)                                         | Appendix  | Active   |                                      |
| DOC-ADR-094 | [`adr/reports/adr-audit-report/aar-010-archive-adr-delta-analysis-historical-inputs.md`](../adr/reports/adr-audit-report/aar-010-archive-adr-delta-analysis-historical-inputs.md)                       | Appendix  | Active   |                                      |
| DOC-ADR-095 | [`adr/reports/adr-audit-report/aar-011-core-invariants-non-negotiables.md`](../adr/reports/adr-audit-report/aar-011-core-invariants-non-negotiables.md)                                                 | Appendix  | Active   |                                      |
| DOC-ADR-096 | [`adr/reports/adr-audit-report/aar-012-mece-axes.md`](../adr/reports/adr-audit-report/aar-012-mece-axes.md)                                                                                             | Appendix  | Active   |                                      |
| DOC-ADR-097 | [`adr/reports/adr-audit-report/aar-013-mece-and-overlap-diagnostics.md`](../adr/reports/adr-audit-report/aar-013-mece-and-overlap-diagnostics.md)                                                       | Appendix  | Active   |                                      |
| DOC-ADR-098 | [`adr/reports/adr-audit-report/aar-014-merge-split-and-new-adr-assessment.md`](../adr/reports/adr-audit-report/aar-014-merge-split-and-new-adr-assessment.md)                                           | Appendix  | Active   |                                      |
| DOC-ADR-099 | [`adr/reports/adr-audit-report/aar-015-proof-obligations-and-quality-gates.md`](../adr/reports/adr-audit-report/aar-015-proof-obligations-and-quality-gates.md)                                         | Appendix  | Active   |                                      |
| DOC-ADR-100 | [`adr/reports/adr-audit-report/aar-016-ci-verification-matrix.md`](../adr/reports/adr-audit-report/aar-016-ci-verification-matrix.md)                                                                   | Appendix  | Active   |                                      |
| DOC-ADR-101 | [`adr/reports/adr-audit-report/aar-017-gap-register.md`](../adr/reports/adr-audit-report/aar-017-gap-register.md)                                                                                       | Appendix  | Active   |                                      |
| DOC-ADR-102 | [`adr/reports/adr-audit-report/aar-018-ssot-drift-scan-core-guides.md`](../adr/reports/adr-audit-report/aar-018-ssot-drift-scan-core-guides.md)                                                         | Appendix  | Active   |                                      |
| DOC-ADR-103 | [`adr/reports/adr-audit-report/aar-019-design-corrections.md`](../adr/reports/adr-audit-report/aar-019-design-corrections.md)                                                                           | Appendix  | Active   |                                      |
| DOC-ADR-104 | [`adr/reports/adr-audit-report/aar-020-field-metaphor-audit.md`](../adr/reports/adr-audit-report/aar-020-field-metaphor-audit.md)                                                                       | Appendix  | Active   |                                      |
| DOC-ADR-105 | [`adr/reports/adr-audit-report/aar-021-target-architecture.md`](../adr/reports/adr-audit-report/aar-021-target-architecture.md)                                                                         | Appendix  | Active   |                                      |
| DOC-ADR-106 | [`adr/reports/adr-audit-report/aar-022-pipeline-dsl-and-orchestration-alignment-extension-only.md`](../adr/reports/adr-audit-report/aar-022-pipeline-dsl-and-orchestration-alignment-extension-only.md) | Appendix  | Active   |                                      |
| DOC-ADR-107 | [`adr/reports/adr-audit-report/aar-023-integration-architecture-pattern-set.md`](../adr/reports/adr-audit-report/aar-023-integration-architecture-pattern-set.md)                                       | Appendix  | Active   |                                      |
| DOC-ADR-108 | [`adr/reports/adr-audit-report/aar-024-adapter-template-canonical.md`](../adr/reports/adr-audit-report/aar-024-adapter-template-canonical.md)                                                           | Appendix  | Active   |                                      |
| DOC-ADR-109 | [`adr/reports/adr-audit-report/aar-025-minimal-app-workflow-and-anti-patterns.md`](../adr/reports/adr-audit-report/aar-025-minimal-app-workflow-and-anti-patterns.md)                                   | Appendix  | Active   |                                      |
| DOC-ADR-110 | [`adr/reports/adr-audit-report/aar-026-constraint-to-adr-traceability-matrix.md`](../adr/reports/adr-audit-report/aar-026-constraint-to-adr-traceability-matrix.md)                                     | Appendix  | Active   |                                      |
| DOC-ADR-111 | [`adr/reports/adr-audit-report/aar-027-optimization-mapping-before-to-after.md`](../adr/reports/adr-audit-report/aar-027-optimization-mapping-before-to-after.md)                                       | Appendix  | Active   |                                      |
| DOC-ADR-112 | [`adr/reports/adr-audit-report/aar-028-post-029-adr-snapshot.md`](../adr/reports/adr-audit-report/aar-028-post-029-adr-snapshot.md)                                                                     | Appendix  | Active   |                                      |
| DOC-ADR-113 | [`adr/reports/adr-audit-report/aar-029-adr-set-shape-snapshot.md`](../adr/reports/adr-audit-report/aar-029-adr-set-shape-snapshot.md)                                                                   | Appendix  | Active   |                                      |
| DOC-ADR-114 | [`adr/reports/adr-audit-report/aar-030-adr-ordering-plan.md`](../adr/reports/adr-audit-report/aar-030-adr-ordering-plan.md)                                                                             | Appendix  | Active   |                                      |
| DOC-ADR-115 | [`adr/reports/adr-audit-report/aar-031-future-adr-extension-guide.md`](../adr/reports/adr-audit-report/aar-031-future-adr-extension-guide.md)                                                           | Appendix  | Active   |                                      |
| DOC-ADR-116 | [`adr/reports/adr-audit-report/aar-032-next-step-plan-sustainment-and-expansion.md`](../adr/reports/adr-audit-report/aar-032-next-step-plan-sustainment-and-expansion.md)                               | Appendix  | Active   |                                      |
| DOC-ADR-117 | [`adr/reports/adr-audit-report/aar-033-conclusion.md`](../adr/reports/adr-audit-report/aar-033-conclusion.md)                                                                                           | Appendix  | Active   |                                      |
| DOC-ADR-118 | [`adr/reports/adr-audit-report/aar-034-acceptance-summary.md`](../adr/reports/adr-audit-report/aar-034-acceptance-summary.md)                                                                           | Appendix  | Active   |                                      |
| DOC-ADR-119 | [`adr/reports/adr-audit-report/aar-035-execution-status.md`](../adr/reports/adr-audit-report/aar-035-execution-status.md)                                                                               | Appendix  | Active   |                                      |
| DOC-ADR-041 | [`adr/templates/adr-template.md`](../adr/templates/adr-template.md)                                                                                                                                     | Template  | Draft    |                                      |

### Tool & Process Decisions

| Doc ID      | Path                                                                                                                                                                      | Role     | Status | Notes                                          |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | ------ | ---------------------------------------------- |
| DOC-DEC-002 | [`dec/README.md`](../dec/README.md)                                                                                                                                       | Index    | Active | DEC index and navigation                       |
| DOC-DEC-001 | [`dec/accepted/dec-001-open-spec-governance.md`](../dec/accepted/dec-001-open-spec-governance.md)                                                                         | ADR      | Active | DEC-001 OpenSpec governance                    |
| DOC-DEC-004 | [`dec/accepted/dec-002-architecture-tooling-structurizr.md`](../dec/accepted/dec-002-architecture-tooling-structurizr.md)                                                 | ADR      | Active | DEC-002 Structurizr tooling decision           |
| DOC-DEC-005 | [`dec/accepted/dec-003-architecture-tooling-likec4.md`](../dec/accepted/dec-003-architecture-tooling-likec4.md)                                                           | ADR      | Active | DEC-003 LikeC4 tooling decision                |
| DOC-DEC-006 | [`dec/accepted/dec-004-architecture-checks-python.md`](../dec/accepted/dec-004-architecture-checks-python.md)                                                             | ADR      | Active | DEC-004 Python checks decision                 |
| DOC-DEC-007 | [`dec/accepted/dec-006-enterprise-agentic-control-plane.md`](../dec/accepted/dec-006-enterprise-agentic-control-plane.md)                                                 | ADR      | Active | DEC-006 enterprise control plane               |
| DOC-DEC-008 | [`dec/accepted/dec-007-provider-boundary-and-single-master-enforcement.md`](../dec/accepted/dec-007-provider-boundary-and-single-master-enforcement.md)                   | ADR      | Active | DEC-007 provider boundary enforcement          |
| DOC-DEC-009 | [`dec/accepted/dec-008-openspec-only-sdd-toolchain.md`](../dec/accepted/dec-008-openspec-only-sdd-toolchain.md)                                                           | ADR      | Active | DEC-008 OpenSpec-only SDD toolchain            |
| DOC-DEC-011 | [`dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md`](../dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md) | Spec     | Active |                                                |
| DOC-DEC-012 | [`dec/archive/dec-005-superseded-sdd-tooling-selection.md`](../dec/archive/dec-005-superseded-sdd-tooling-selection.md)                                                   | Spec     | Active |                                                |
| DOC-DEC-010 | [`dec/templates/dec-template.md`](../dec/templates/dec-template.md)                                                                                                       | Template | Active | Template for new tooling and process decisions |

### Guides

| Doc ID        | Path                                                                                                                                                  | Role  | Status | Notes |
| ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | ----- | ------ | ----- |
| DOC-GUIDE-011 | [`guides/README.md`](../guides/README.md)                                                                                                             | Index | Active |       |
| DOC-GUIDE-015 | [`guides/design/design-style-guide.md`](../guides/design/design-style-guide.md)                                                                       | Spec  | Active |       |
| DOC-GUIDE-026 | [`guides/fp/README.md`](../guides/fp/README.md)                                                                                                       | Index | Active |       |
| DOC-GUIDE-027 | [`guides/perf/README.md`](../guides/perf/README.md)                                                                                                   | Index | Active |       |
| DOC-GUIDE-028 | [`guides/perf/benchmarks.md`](../guides/perf/benchmarks.md)                                                                                           | Spec  | Active |       |
| DOC-GUIDE-029 | [`guides/perf/resource-limits-tuning.md`](../guides/perf/resource-limits-tuning.md)                                                                   | Spec  | Active |       |
| DOC-GUIDE-030 | [`guides/perf/troubleshooting.md`](../guides/perf/troubleshooting.md)                                                                                 | Spec  | Active |       |
| DOC-GUIDE-031 | [`guides/reference/README.md`](../guides/reference/README.md)                                                                                         | Index | Active |       |
| DOC-GUIDE-032 | [`guides/reference/archive/control-plane-unified-operating-baseline.md`](../guides/reference/archive/control-plane-unified-operating-baseline.md)     | Spec  | Active |       |
| DOC-GUIDE-033 | [`guides/reference/autonomous-execution.md`](../guides/reference/autonomous-execution.md)                                                             | Spec  | Active |       |
| DOC-GUIDE-034 | [`guides/reference/developer-cheatsheet.md`](../guides/reference/developer-cheatsheet.md)                                                             | Spec  | Active |       |
| DOC-GUIDE-012 | [`guides/reference/docker-first-runtime-governance-roadmap.md`](../guides/reference/docker-first-runtime-governance-roadmap.md)                       | Spec  | Active |       |
| DOC-GUIDE-035 | [`guides/reference/documentation-operating-model.md`](../guides/reference/documentation-operating-model.md)                                           | Spec  | Active |       |
| DOC-GUIDE-036 | [`guides/reference/documentation-style-guide.md`](../guides/reference/documentation-style-guide.md)                                                   | Spec  | Active |       |
| DOC-GUIDE-037 | [`guides/reference/documentation-system-adoption.md`](../guides/reference/documentation-system-adoption.md)                                           | Spec  | Active |       |
| DOC-GUIDE-038 | [`guides/reference/glossary.md`](../guides/reference/glossary.md)                                                                                     | Spec  | Active |       |
| DOC-GUIDE-039 | [`guides/reference/ide-tooling.md`](../guides/reference/ide-tooling.md)                                                                               | Spec  | Active |       |
| DOC-GUIDE-043 | [`guides/reference/package-metadata-policy.md`](../guides/reference/package-metadata-policy.md)                                                       | Spec  | Active |       |
| DOC-GUIDE-040 | [`guides/reference/quick-reference.md`](../guides/reference/quick-reference.md)                                                                       | Spec  | Active |       |
| DOC-GUIDE-013 | [`guides/reference/repo-governance-executive-brief.md`](../guides/reference/repo-governance-executive-brief.md)                                       | Spec  | Active |       |
| DOC-GUIDE-014 | [`guides/reference/repo-governance-operating-model.md`](../guides/reference/repo-governance-operating-model.md)                                       | Spec  | Active |       |
| DOC-GUIDE-018 | [`guides/reference/repo-layout.md`](../guides/reference/repo-layout.md)                                                                               | Spec  | Active |       |
| DOC-GUIDE-016 | [`guides/reference/runbook-registry.md`](../guides/reference/runbook-registry.md)                                                                     | Spec  | Active |       |
| DOC-GUIDE-019 | [`guides/reference/spec-workflow.md`](../guides/reference/spec-workflow.md)                                                                           | Spec  | Active |       |
| DOC-GUIDE-017 | [`guides/reference/temporal-migration-playbook.md`](../guides/reference/temporal-migration-playbook.md)                                               | Spec  | Active |       |
| DOC-GUIDE-041 | [`guides/reference/testing-strategy.md`](../guides/reference/testing-strategy.md)                                                                     | Spec  | Active |       |
| DOC-GUIDE-020 | [`guides/usage/README.md`](../guides/usage/README.md)                                                                                                 | Index | Active |       |
| DOC-GUIDE-022 | [`guides/usage/application-patterns.md`](../guides/usage/application-patterns.md)                                                                     | Spec  | Active |       |
| DOC-GUIDE-023 | [`guides/usage/application-patterns/system-spec-and-pipeline-patterns.md`](../guides/usage/application-patterns/system-spec-and-pipeline-patterns.md) | Spec  | Active |       |
| DOC-GUIDE-021 | [`guides/usage/code-examples.md`](../guides/usage/code-examples.md)                                                                                   | Spec  | Active |       |
| DOC-GUIDE-042 | [`guides/usage/enterprise-positioning.md`](../guides/usage/enterprise-positioning.md)                                                                 | Spec  | Active |       |
| DOC-GUIDE-024 | [`guides/usage/migration-guide.md`](../guides/usage/migration-guide.md)                                                                               | Spec  | Active |       |
| DOC-GUIDE-025 | [`guides/usage/migration-guide/best-practices-and-troubleshooting.md`](../guides/usage/migration-guide/best-practices-and-troubleshooting.md)         | Spec  | Active |       |

### Data Platform Guides

| Doc ID       | Path                                                                                                                              | Role  | Status | Notes |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------- | ----- | ------ | ----- |
| DOC-DATA-002 | [`guides/data-platform/README.md`](../guides/data-platform/README.md)                                                             | Index | Active |       |
| DOC-DATA-004 | [`guides/data-platform/adapters.md`](../guides/data-platform/adapters.md)                                                         | Spec  | Active |       |
| DOC-DATA-003 | [`guides/data-platform/appendix.md`](../guides/data-platform/appendix.md)                                                         | Spec  | Active |       |
| DOC-DATA-008 | [`guides/data-platform/connectors.md`](../guides/data-platform/connectors.md)                                                     | Spec  | Active |       |
| DOC-DATA-005 | [`guides/data-platform/connectors/quant-daily-e2e.md`](../guides/data-platform/connectors/quant-daily-e2e.md)                     | Spec  | Active |       |
| DOC-DATA-006 | [`guides/data-platform/connectors/rdbms-to-dolphindb.md`](../guides/data-platform/connectors/rdbms-to-dolphindb.md)               | Spec  | Active |       |
| DOC-DATA-007 | [`guides/data-platform/connectors/sql-and-dolphindb.md`](../guides/data-platform/connectors/sql-and-dolphindb.md)                 | Spec  | Active |       |
| DOC-DATA-009 | [`guides/data-platform/data-platform-overview.md`](../guides/data-platform/data-platform-overview.md)                             | Spec  | Active |       |
| DOC-DATA-010 | [`guides/data-platform/dsl.md`](../guides/data-platform/dsl.md)                                                                   | Spec  | Active |       |
| DOC-DATA-011 | [`guides/data-platform/governance-observability.md`](../guides/data-platform/governance-observability.md)                         | Spec  | Active |       |
| DOC-DATA-012 | [`guides/data-platform/ir-execution-architecture.md`](../guides/data-platform/ir-execution-architecture.md)                       | Spec  | Active |       |
| DOC-DATA-016 | [`guides/data-platform/operations.md`](../guides/data-platform/operations.md)                                                     | Spec  | Active |       |
| DOC-DATA-013 | [`guides/data-platform/operations/governance-and-compliance.md`](../guides/data-platform/operations/governance-and-compliance.md) | Spec  | Active |       |
| DOC-DATA-014 | [`guides/data-platform/operations/hot-path-sla-5s.md`](../guides/data-platform/operations/hot-path-sla-5s.md)                     | Spec  | Active |       |
| DOC-DATA-015 | [`guides/data-platform/operations/incident-template.md`](../guides/data-platform/operations/incident-template.md)                 | Spec  | Active |       |
| DOC-DATA-017 | [`guides/data-platform/pit-cdc/foundations.md`](../guides/data-platform/pit-cdc/foundations.md)                                   | Spec  | Active |       |
| DOC-DATA-018 | [`guides/data-platform/quant-platform-blueprint.md`](../guides/data-platform/quant-platform-blueprint.md)                         | Spec  | Active |       |
| DOC-DATA-001 | [`guides/data-platform/spec-plan-runner.md`](../guides/data-platform/spec-plan-runner.md)                                         | Spec  | Active |       |

### Planning

| Doc ID       | Path                                                                                                                                                                    | Role     | Status | Notes                                                     |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | ------ | --------------------------------------------------------- |
| DOC-PLAN-005 | [`planning/README.md`](../planning/README.md)                                                                                                                           | Index    | Active |                                                           |
| DOC-PLAN-080 | [`planning/archive/co-001-enterprise-agentic-platform-cutover-playbook.md`](../planning/archive/co-001-enterprise-agentic-platform-cutover-playbook.md)                 | Spec     | Active |                                                           |
| DOC-PLAN-081 | [`planning/archive/co-004-toolchain-integration-and-replacement-matrix.md`](../planning/archive/co-004-toolchain-integration-and-replacement-matrix.md)                 | Spec     | Active |                                                           |
| DOC-PLAN-082 | [`planning/archive/co-005-unattended-execution-full-roadmap.md`](../planning/archive/co-005-unattended-execution-full-roadmap.md)                                       | Spec     | Active |                                                           |
| DOC-PLAN-083 | [`planning/archive/co-006-agentic-toolchain-runtime-stack.md`](../planning/archive/co-006-agentic-toolchain-runtime-stack.md)                                           | Spec     | Active |                                                           |
| DOC-PLAN-084 | [`planning/archive/co-007-provider-readiness-boundary-productionization-plan.md`](../planning/archive/co-007-provider-readiness-boundary-productionization-plan.md)     | Spec     | Active |                                                           |
| DOC-PLAN-085 | [`planning/archive/co-008-provider-authority-acceptance-gate-catalog.md`](../planning/archive/co-008-provider-authority-acceptance-gate-catalog.md)                     | Spec     | Active |                                                           |
| DOC-PLAN-086 | [`planning/archive/co-009-cutover-stage-orchestration-protocol.md`](../planning/archive/co-009-cutover-stage-orchestration-protocol.md)                                 | Spec     | Active |                                                           |
| DOC-PLAN-087 | [`planning/archive/co-010-openspec-inventory-and-cutover-matrix.md`](../planning/archive/co-010-openspec-inventory-and-cutover-matrix.md)                               | Spec     | Active |                                                           |
| DOC-PLAN-088 | [`planning/archive/eco-001-ecosystem-plan.md`](../planning/archive/eco-001-ecosystem-plan.md)                                                                           | Spec     | Active |                                                           |
| DOC-PLAN-089 | [`planning/archive/eco-002-ssot-alignment-checklist.md`](../planning/archive/eco-002-ssot-alignment-checklist.md)                                                       | Spec     | Active |                                                           |
| DOC-PLAN-090 | [`planning/archive/eco-003-closed-loop-checklist.md`](../planning/archive/eco-003-closed-loop-checklist.md)                                                             | Spec     | Active |                                                           |
| DOC-PLAN-091 | [`planning/archive/eco-004-architecture-map-and-progress-ledger.md`](../planning/archive/eco-004-architecture-map-and-progress-ledger.md)                               | Spec     | Active |                                                           |
| DOC-PLAN-092 | [`planning/archive/ir-001-execution-plan.md`](../planning/archive/ir-001-execution-plan.md)                                                                             | Spec     | Active |                                                           |
| DOC-PLAN-037 | [`planning/cutover/README.md`](../planning/cutover/README.md)                                                                                                           | Index    | Active | Enterprise cutover index                                  |
| DOC-PLAN-039 | [`planning/cutover/co-002-cross-dialog-continuity-protocol.md`](../planning/cutover/co-002-cross-dialog-continuity-protocol.md)                                         | Planning | Active | Cross-dialog recovery contract                            |
| DOC-PLAN-040 | [`planning/cutover/co-003-execution-checkpoint-log-template.md`](../planning/cutover/co-003-execution-checkpoint-log-template.md)                                       | Template | Active | Checkpoint log template                                   |
| DOC-PLAN-056 | [`planning/cutover/co-011-operational-closeout-pilot-checklist-and-dry-run.md`](../planning/cutover/co-011-operational-closeout-pilot-checklist-and-dry-run.md)         | Planning | Active | Operational closeout pilot checklist and dry-run protocol |
| DOC-PLAN-059 | [`planning/ecosystem/archive/authority-lock-gitlab-single-master-plan.md`](../planning/ecosystem/archive/authority-lock-gitlab-single-master-plan.md)                   | Spec     | Active |                                                           |
| DOC-PLAN-060 | [`planning/ecosystem/archive/enterprise-agentic-full-picture-blueprint.md`](../planning/ecosystem/archive/enterprise-agentic-full-picture-blueprint.md)                 | Spec     | Active |                                                           |
| DOC-PLAN-061 | [`planning/ecosystem/archive/enterprise-agentic-master-execution-plan.md`](../planning/ecosystem/archive/enterprise-agentic-master-execution-plan.md)                   | Spec     | Active |                                                           |
| DOC-PLAN-062 | [`planning/ecosystem/archive/information-architecture-canonicalization-plan.md`](../planning/ecosystem/archive/information-architecture-canonicalization-plan.md)       | Spec     | Active |                                                           |
| DOC-PLAN-096 | [`planning/ecosystem/eco-001-ecosystem-plan.md`](../planning/ecosystem/eco-001-ecosystem-plan.md)                                                                       | Spec     | Active |                                                           |
| DOC-PLAN-094 | [`planning/ecosystem/eco-004-architecture-map-and-progress-ledger.md`](../planning/ecosystem/eco-004-architecture-map-and-progress-ledger.md)                           | Spec     | Active |                                                           |
| DOC-PLAN-006 | [`planning/ecosystem/eco-005-ecosystem-plan-appendix.md`](../planning/ecosystem/eco-005-ecosystem-plan-appendix.md)                                                     | Appendix | Active | Ecosystem plan appendix                                   |
| DOC-PLAN-093 | [`planning/ecosystem/eco-006-modern-tooling-replacement-matrix.md`](../planning/ecosystem/eco-006-modern-tooling-replacement-matrix.md)                                 | Spec     | Active |                                                           |
| DOC-PLAN-064 | [`planning/ecosystem/ecosystem-plan/core-architecture-overview.md`](../planning/ecosystem/ecosystem-plan/core-architecture-overview.md)                                 | Spec     | Active |                                                           |
| DOC-PLAN-065 | [`planning/ecosystem/ecosystem-plan/core-dependency-policy.md`](../planning/ecosystem/ecosystem-plan/core-dependency-policy.md)                                         | Spec     | Active |                                                           |
| DOC-PLAN-066 | [`planning/ecosystem/ecosystem-plan/core-scope-di-effect-core.md`](../planning/ecosystem/ecosystem-plan/core-scope-di-effect-core.md)                                   | Spec     | Active |                                                           |
| DOC-PLAN-063 | [`planning/ecosystem/ecosystem-plan/design-ssot-alignment.md`](../planning/ecosystem/ecosystem-plan/design-ssot-alignment.md)                                           | Spec     | Active |                                                           |
| DOC-PLAN-017 | [`planning/ecosystem/ecosystem-plan/eco-010-observability-package-detail.md`](../planning/ecosystem/ecosystem-plan/eco-010-observability-package-detail.md)             | Planning | Active |                                                           |
| DOC-PLAN-018 | [`planning/ecosystem/ecosystem-plan/eco-011-testing-package-detail.md`](../planning/ecosystem/ecosystem-plan/eco-011-testing-package-detail.md)                         | Planning | Active |                                                           |
| DOC-PLAN-019 | [`planning/ecosystem/ecosystem-plan/eco-012-functional-and-data-package-detail.md`](../planning/ecosystem/ecosystem-plan/eco-012-functional-and-data-package-detail.md) | Planning | Active |                                                           |
| DOC-PLAN-020 | [`planning/ecosystem/ecosystem-plan/eco-013-monorepo-layout.md`](../planning/ecosystem/ecosystem-plan/eco-013-monorepo-layout.md)                                       | Planning | Active |                                                           |
| DOC-PLAN-021 | [`planning/ecosystem/ecosystem-plan/eco-014-versioning-and-release.md`](../planning/ecosystem/ecosystem-plan/eco-014-versioning-and-release.md)                         | Planning | Active |                                                           |
| DOC-PLAN-022 | [`planning/ecosystem/ecosystem-plan/eco-015-migration-guidance.md`](../planning/ecosystem/ecosystem-plan/eco-015-migration-guidance.md)                                 | Planning | Active |                                                           |
| DOC-PLAN-023 | [`planning/ecosystem/ecosystem-plan/eco-016-risk-register.md`](../planning/ecosystem/ecosystem-plan/eco-016-risk-register.md)                                           | Planning | Active |                                                           |
| DOC-PLAN-024 | [`planning/ecosystem/ecosystem-plan/eco-017-expert-committee-review-summary.md`](../planning/ecosystem/ecosystem-plan/eco-017-expert-committee-review-summary.md)       | Planning | Active |                                                           |
| DOC-PLAN-025 | [`planning/ecosystem/ecosystem-plan/eco-018-multi-agent-coordination-roadmap.md`](../planning/ecosystem/ecosystem-plan/eco-018-multi-agent-coordination-roadmap.md)     | Planning | Active |                                                           |
| DOC-PLAN-026 | [`planning/ecosystem/ecosystem-plan/eco-019-open-decisions.md`](../planning/ecosystem/ecosystem-plan/eco-019-open-decisions.md)                                         | Planning | Active |                                                           |
| DOC-PLAN-027 | [`planning/ecosystem/ecosystem-plan/eco-020-next-actions.md`](../planning/ecosystem/ecosystem-plan/eco-020-next-actions.md)                                             | Planning | Active |                                                           |
| DOC-PLAN-028 | [`planning/ecosystem/ecosystem-plan/eco-021-execution-roadmap-stages-0-5.md`](../planning/ecosystem/ecosystem-plan/eco-021-execution-roadmap-stages-0-5.md)             | Planning | Active |                                                           |
| DOC-PLAN-067 | [`planning/ecosystem/ecosystem-plan/executive-summary.md`](../planning/ecosystem/ecosystem-plan/executive-summary.md)                                                   | Spec     | Active |                                                           |
| DOC-PLAN-068 | [`planning/ecosystem/ecosystem-plan/extension-panorama-full-ecosystem.md`](../planning/ecosystem/ecosystem-plan/extension-panorama-full-ecosystem.md)                   | Spec     | Active |                                                           |
| DOC-PLAN-069 | [`planning/ecosystem/ecosystem-plan/goals.md`](../planning/ecosystem/ecosystem-plan/goals.md)                                                                           | Spec     | Active |                                                           |
| DOC-PLAN-070 | [`planning/ecosystem/ecosystem-plan/non-goals.md`](../planning/ecosystem/ecosystem-plan/non-goals.md)                                                                   | Spec     | Active |                                                           |
| DOC-PLAN-071 | [`planning/ecosystem/ecosystem-plan/stdlib-scope-di-effect-stdlib.md`](../planning/ecosystem/ecosystem-plan/stdlib-scope-di-effect-stdlib.md)                           | Spec     | Active |                                                           |
| DOC-PLAN-095 | [`planning/ir/ir-001-execution-plan.md`](../planning/ir/ir-001-execution-plan.md)                                                                                       | Spec     | Active |                                                           |
| DOC-PLAN-072 | [`planning/ir/ir-execution-plan/cross-agent-coordination.md`](../planning/ir/ir-execution-plan/cross-agent-coordination.md)                                             | Spec     | Active |                                                           |
| DOC-PLAN-073 | [`planning/ir/ir-execution-plan/data-platform-scenario-mapping.md`](../planning/ir/ir-execution-plan/data-platform-scenario-mapping.md)                                 | Spec     | Active |                                                           |
| DOC-PLAN-074 | [`planning/ir/ir-execution-plan/effort-risk-decisions-and-references.md`](../planning/ir/ir-execution-plan/effort-risk-decisions-and-references.md)                     | Spec     | Active |                                                           |
| DOC-PLAN-075 | [`planning/ir/ir-execution-plan/executive-summary-and-goals.md`](../planning/ir/ir-execution-plan/executive-summary-and-goals.md)                                       | Spec     | Active |                                                           |
| DOC-PLAN-076 | [`planning/ir/ir-execution-plan/stage-0-1-implementation-tasks-and-footprint.md`](../planning/ir/ir-execution-plan/stage-0-1-implementation-tasks-and-footprint.md)     | Spec     | Active |                                                           |
| DOC-PLAN-077 | [`planning/ir/ir-execution-plan/stage-2-6-detailed-plan.md`](../planning/ir/ir-execution-plan/stage-2-6-detailed-plan.md)                                               | Spec     | Active |                                                           |
| DOC-PLAN-078 | [`planning/ir/ir-execution-plan/stage-2-6-execution-breakdown.md`](../planning/ir/ir-execution-plan/stage-2-6-execution-breakdown.md)                                   | Spec     | Active |                                                           |
| DOC-PLAN-079 | [`planning/ir/ir-execution-plan/stage-plan-month-1.md`](../planning/ir/ir-execution-plan/stage-plan-month-1.md)                                                         | Spec     | Active |                                                           |
| DOC-PLAN-057 | [`planning/next-steps-roadmap-appendix.md`](../planning/next-steps-roadmap-appendix.md)                                                                                 | Spec     | Active |                                                           |
| DOC-PLAN-058 | [`planning/next-steps-roadmap.md`](../planning/next-steps-roadmap.md)                                                                                                   | Spec     | Active |                                                           |

### Operations

| Doc ID      | Path                                                                                                                                                                                | Role  | Status | Notes |
| ----------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----- | ------ | ----- |
| DOC-OPS-006 | [`operations/agentic-workspace.md`](../operations/agentic-workspace.md)                                                                                                             | Spec  | Active |       |
| DOC-OPS-029 | [`operations/blueprint/README.md`](../operations/blueprint/README.md)                                                                                                               | Index | Active |       |
| DOC-OPS-007 | [`operations/blueprint/bp-001-repository-mechanism-landscape.md`](../operations/blueprint/bp-001-repository-mechanism-landscape.md)                                                 | Spec  | Active |       |
| DOC-OPS-008 | [`operations/blueprint/bp-002-local-first-pluggable-architecture.md`](../operations/blueprint/bp-002-local-first-pluggable-architecture.md)                                         | Spec  | Active |       |
| DOC-OPS-009 | [`operations/blueprint/bp-003-docos-design.md`](../operations/blueprint/bp-003-docos-design.md)                                                                                     | Spec  | Active |       |
| DOC-OPS-010 | [`operations/blueprint/bp-004-implementation-program-and-legacy-erasure.md`](../operations/blueprint/bp-004-implementation-program-and-legacy-erasure.md)                           | Spec  | Active |       |
| DOC-OPS-011 | [`operations/blueprint/bp-005-ide-adapter-strategy-pycharm-vscode.md`](../operations/blueprint/bp-005-ide-adapter-strategy-pycharm-vscode.md)                                       | Spec  | Active |       |
| DOC-OPS-012 | [`operations/blueprint/bp-006-tool-capability-contract-openspec.md`](../operations/blueprint/bp-006-tool-capability-contract-openspec.md)                                           | Spec  | Active |       |
| DOC-OPS-013 | [`operations/blueprint/bp-007-w0-baseline-freeze-conflict-matrix.md`](../operations/blueprint/bp-007-w0-baseline-freeze-conflict-matrix.md)                                         | Spec  | Active |       |
| DOC-OPS-014 | [`operations/blueprint/bp-008-execution-wave-status-and-next-batch.md`](../operations/blueprint/bp-008-execution-wave-status-and-next-batch.md)                                     | Spec  | Active |       |
| DOC-OPS-015 | [`operations/blueprint/bp-009-stability-window-and-doc-governance-playbook.md`](../operations/blueprint/bp-009-stability-window-and-doc-governance-playbook.md)                     | Spec  | Active |       |
| DOC-OPS-016 | [`operations/blueprint/bp-010-p4-master-switch-live-verification.md`](../operations/blueprint/bp-010-p4-master-switch-live-verification.md)                                         | Spec  | Active |       |
| DOC-OPS-017 | [`operations/blueprint/bp-011-p4-master-switch-snapshot-runbook.md`](../operations/blueprint/bp-011-p4-master-switch-snapshot-runbook.md)                                           | Spec  | Active |       |
| DOC-OPS-018 | [`operations/blueprint/bp-012-p4-ops-cycle-live-verification.md`](../operations/blueprint/bp-012-p4-ops-cycle-live-verification.md)                                                 | Spec  | Active |       |
| DOC-OPS-019 | [`operations/blueprint/bp-013-active-scope-guard-and-provider-contract-decoupling.md`](../operations/blueprint/bp-013-active-scope-guard-and-provider-contract-decoupling.md)       | Spec  | Active |       |
| DOC-OPS-020 | [`operations/blueprint/bp-014-p6-legacy-theme-pruning-roadmap.md`](../operations/blueprint/bp-014-p6-legacy-theme-pruning-roadmap.md)                                               | Spec  | Active |       |
| DOC-OPS-021 | [`operations/blueprint/bp-015-p6-legacy-archive-candidate-queue.md`](../operations/blueprint/bp-015-p6-legacy-archive-candidate-queue.md)                                           | Spec  | Active |       |
| DOC-OPS-022 | [`operations/blueprint/bp-016-acceptance-closeout-and-baseline-freeze.md`](../operations/blueprint/bp-016-acceptance-closeout-and-baseline-freeze.md)                               | Spec  | Active |       |
| DOC-OPS-023 | [`operations/blueprint/bp-017-run-mode-operations-and-slo.md`](../operations/blueprint/bp-017-run-mode-operations-and-slo.md)                                                       | Spec  | Active |       |
| DOC-OPS-024 | [`operations/blueprint/bp-018-weekly-run-mode-report-template.md`](../operations/blueprint/bp-018-weekly-run-mode-report-template.md)                                               | Spec  | Active |       |
| DOC-OPS-025 | [`operations/blueprint/bp-019-monthly-full-chain-rehearsal-2026-03.md`](../operations/blueprint/bp-019-monthly-full-chain-rehearsal-2026-03.md)                                     | Spec  | Active |       |
| DOC-OPS-026 | [`operations/blueprint/bp-020-blueprint-authority-and-historical-entry-map.md`](../operations/blueprint/bp-020-blueprint-authority-and-historical-entry-map.md)                     | Spec  | Active |       |
| DOC-OPS-027 | [`operations/blueprint/bp-021-problem-triggered-execution-and-handoff-hardening-plan.md`](../operations/blueprint/bp-021-problem-triggered-execution-and-handoff-hardening-plan.md) | Spec  | Active |       |
| DOC-OPS-028 | [`operations/blueprint/bp-022-repo-ontology-and-repoos-control-plane.md`](../operations/blueprint/bp-022-repo-ontology-and-repoos-control-plane.md)                                 | Spec  | Active |       |
| DOC-OPS-004 | [`operations/blueprint/bp-023-claim-centric-living-system-blueprint.md`](../operations/blueprint/bp-023-claim-centric-living-system-blueprint.md)                                   | Spec  | Active |       |
| DOC-OPS-005 | [`operations/blueprint/bp-024-full-mechanism-coverage-and-convergence-map.md`](../operations/blueprint/bp-024-full-mechanism-coverage-and-convergence-map.md)                       | Spec  | Active |       |
| DOC-OPS-037 | [`operations/blueprint/bp-025-kernel-convergence-and-residue-erasure.md`](../operations/blueprint/bp-025-kernel-convergence-and-residue-erasure.md)                                 | Spec  | Active |       |
| DOC-OPS-038 | [`operations/blueprint/bp-026-tao-system-full-landing-plan.md`](../operations/blueprint/bp-026-tao-system-full-landing-plan.md)                                                     | Spec  | Active |       |
| DOC-OPS-030 | [`operations/ci-checklist.md`](../operations/ci-checklist.md)                                                                                                                       | Spec  | Active |       |
| DOC-OPS-031 | [`operations/ci-contract.md`](../operations/ci-contract.md)                                                                                                                         | Spec  | Active |       |
| DOC-OPS-032 | [`operations/deployment-checklist.md`](../operations/deployment-checklist.md)                                                                                                       | Spec  | Active |       |
| DOC-OPS-039 | [`operations/gitlab-ci-failure-triage.md`](../operations/gitlab-ci-failure-triage.md)                                                                                               | Spec  | Active |       |
| DOC-OPS-033 | [`operations/notice.md`](../operations/notice.md)                                                                                                                                   | Spec  | Active |       |
| DOC-OPS-034 | [`operations/registry-guide.md`](../operations/registry-guide.md)                                                                                                                   | Spec  | Active |       |
| DOC-OPS-003 | [`operations/release/CHANGELOG.md`](../operations/release/CHANGELOG.md)                                                                                                             | Spec  | Active |       |
| DOC-OPS-036 | [`operations/release/README.md`](../operations/release/README.md)                                                                                                                   | Index | Active |       |
| DOC-OPS-035 | [`operations/release/gitlab-release-guide.md`](../operations/release/gitlab-release-guide.md)                                                                                       | Spec  | Active |       |
| DOC-OPS-002 | [`operations/release/release-notes-v030.md`](../operations/release/release-notes-v030.md)                                                                                           | Spec  | Active |       |

### Onboarding

| Doc ID          | Path                                                                        | Role | Status | Notes |
| --------------- | --------------------------------------------------------------------------- | ---- | ------ | ----- |
| DOC-ONBOARD-001 | [`onboarding/contributing.md`](../onboarding/contributing.md)               | Spec | Active |       |
| DOC-ONBOARD-002 | [`onboarding/doc-structure.md`](../onboarding/doc-structure.md)             | Spec | Active |       |
| DOC-ONBOARD-003 | [`onboarding/getting-started.md`](../onboarding/getting-started.md)         | Spec | Active |       |
| DOC-ONBOARD-004 | [`onboarding/guidelines-overview.md`](../onboarding/guidelines-overview.md) | Spec | Active |       |
| DOC-ONBOARD-005 | [`onboarding/how-to-read.md`](../onboarding/how-to-read.md)                 | Spec | Active |       |
| DOC-ONBOARD-006 | [`onboarding/rules-overview.md`](../onboarding/rules-overview.md)           | Spec | Active |       |

### Research

| Doc ID           | Path                                                                                                                                                                            | Role  | Status | Notes |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----- | ------ | ----- |
| DOC-RESEARCH-255 | [`studies/README.md`](../studies/README.md)                                                                                                                                     | Index | Active |       |
| DOC-RESEARCH-262 | [`studies/archive/control-plane-operating-model-v1.md`](../studies/archive/control-plane-operating-model-v1.md)                                                                 | Spec  | Active |       |
| DOC-RESEARCH-244 | [`studies/creative-mode-template.md`](../studies/creative-mode-template.md)                                                                                                     | Spec  | Active |       |
| DOC-RESEARCH-254 | [`studies/platform/governance/README.md`](../studies/platform/governance/README.md)                                                                                             | Index | Active |       |
| DOC-RESEARCH-032 | [`studies/platform/governance/access-access-masking.md`](../studies/platform/governance/access-access-masking.md)                                                               | Spec  | Active |       |
| DOC-RESEARCH-033 | [`studies/platform/governance/access-audit-report.md`](../studies/platform/governance/access-audit-report.md)                                                                   | Spec  | Active |       |
| DOC-RESEARCH-034 | [`studies/platform/governance/access-isolation.md`](../studies/platform/governance/access-isolation.md)                                                                         | Spec  | Active |       |
| DOC-RESEARCH-035 | [`studies/platform/governance/access-job-governance.md`](../studies/platform/governance/access-job-governance.md)                                                               | Spec  | Active |       |
| DOC-RESEARCH-036 | [`studies/platform/governance/access-query-governance.md`](../studies/platform/governance/access-query-governance.md)                                                           | Spec  | Active |       |
| DOC-RESEARCH-037 | [`studies/platform/governance/access-readme.md`](../studies/platform/governance/access-readme.md)                                                                               | Spec  | Active |       |
| DOC-RESEARCH-051 | [`studies/platform/governance/advanced-backtest-traceability.md`](../studies/platform/governance/advanced-backtest-traceability.md)                                             | Spec  | Active |       |
| DOC-RESEARCH-052 | [`studies/platform/governance/advanced-calendar-alignment.md`](../studies/platform/governance/advanced-calendar-alignment.md)                                                   | Spec  | Active |       |
| DOC-RESEARCH-053 | [`studies/platform/governance/advanced-calendars.md`](../studies/platform/governance/advanced-calendars.md)                                                                     | Spec  | Active |       |
| DOC-RESEARCH-068 | [`studies/platform/governance/advanced-change-freeze.md`](../studies/platform/governance/advanced-change-freeze.md)                                                             | Spec  | Active |       |
| DOC-RESEARCH-069 | [`studies/platform/governance/advanced-contract-tests.md`](../studies/platform/governance/advanced-contract-tests.md)                                                           | Spec  | Active |       |
| DOC-RESEARCH-070 | [`studies/platform/governance/advanced-cross-region-strategy.md`](../studies/platform/governance/advanced-cross-region-strategy.md)                                             | Spec  | Active |       |
| DOC-RESEARCH-071 | [`studies/platform/governance/advanced-dependency-drills.md`](../studies/platform/governance/advanced-dependency-drills.md)                                                     | Spec  | Active |       |
| DOC-RESEARCH-054 | [`studies/platform/governance/advanced-event-orchestration.md`](../studies/platform/governance/advanced-event-orchestration.md)                                                 | Spec  | Active |       |
| DOC-RESEARCH-055 | [`studies/platform/governance/advanced-feature-service.md`](../studies/platform/governance/advanced-feature-service.md)                                                         | Spec  | Active |       |
| DOC-RESEARCH-072 | [`studies/platform/governance/advanced-incident-response.md`](../studies/platform/governance/advanced-incident-response.md)                                                     | Spec  | Active |       |
| DOC-RESEARCH-073 | [`studies/platform/governance/advanced-key-lifecycle.md`](../studies/platform/governance/advanced-key-lifecycle.md)                                                             | Spec  | Active |       |
| DOC-RESEARCH-056 | [`studies/platform/governance/advanced-market-structure.md`](../studies/platform/governance/advanced-market-structure.md)                                                       | Spec  | Active |       |
| DOC-RESEARCH-074 | [`studies/platform/governance/advanced-platform-value.md`](../studies/platform/governance/advanced-platform-value.md)                                                           | Spec  | Active |       |
| DOC-RESEARCH-075 | [`studies/platform/governance/advanced-portal-self-service.md`](../studies/platform/governance/advanced-portal-self-service.md)                                                 | Spec  | Active |       |
| DOC-RESEARCH-246 | [`studies/platform/governance/advanced-readme-alt.md`](../studies/platform/governance/advanced-readme-alt.md)                                                                   | Spec  | Active |       |
| DOC-RESEARCH-247 | [`studies/platform/governance/advanced-readme.md`](../studies/platform/governance/advanced-readme.md)                                                                           | Spec  | Active |       |
| DOC-RESEARCH-077 | [`studies/platform/governance/advanced-retention-legal-hold.md`](../studies/platform/governance/advanced-retention-legal-hold.md)                                               | Spec  | Active |       |
| DOC-RESEARCH-079 | [`studies/platform/governance/advanced-retirement-notice-windows.md`](../studies/platform/governance/advanced-retirement-notice-windows.md)                                     | Spec  | Active |       |
| DOC-RESEARCH-078 | [`studies/platform/governance/advanced-retirement.md`](../studies/platform/governance/advanced-retirement.md)                                                                   | Spec  | Active |       |
| DOC-RESEARCH-087 | [`studies/platform/governance/audit-accountability-access.md`](../studies/platform/governance/audit-accountability-access.md)                                                   | Spec  | Active |       |
| DOC-RESEARCH-088 | [`studies/platform/governance/audit-api-compat-retention.md`](../studies/platform/governance/audit-api-compat-retention.md)                                                     | Spec  | Active |       |
| DOC-RESEARCH-089 | [`studies/platform/governance/audit-data-map-export.md`](../studies/platform/governance/audit-data-map-export.md)                                                               | Spec  | Active |       |
| DOC-RESEARCH-090 | [`studies/platform/governance/audit-error-budget-lineage.md`](../studies/platform/governance/audit-error-budget-lineage.md)                                                     | Spec  | Active |       |
| DOC-RESEARCH-091 | [`studies/platform/governance/audit-masking-sampling.md`](../studies/platform/governance/audit-masking-sampling.md)                                                             | Spec  | Active |       |
| DOC-RESEARCH-092 | [`studies/platform/governance/audit-readme.md`](../studies/platform/governance/audit-readme.md)                                                                                 | Spec  | Active |       |
| DOC-RESEARCH-045 | [`studies/platform/governance/compliance-backup-restore.md`](../studies/platform/governance/compliance-backup-restore.md)                                                       | Spec  | Active |       |
| DOC-RESEARCH-046 | [`studies/platform/governance/compliance-export-compliance.md`](../studies/platform/governance/compliance-export-compliance.md)                                                 | Spec  | Active |       |
| DOC-RESEARCH-047 | [`studies/platform/governance/compliance-governance-kpis.md`](../studies/platform/governance/compliance-governance-kpis.md)                                                     | Spec  | Active |       |
| DOC-RESEARCH-048 | [`studies/platform/governance/compliance-readme.md`](../studies/platform/governance/compliance-readme.md)                                                                       | Spec  | Active |       |
| DOC-RESEARCH-049 | [`studies/platform/governance/compliance-reconciliation.md`](../studies/platform/governance/compliance-reconciliation.md)                                                       | Spec  | Active |       |
| DOC-RESEARCH-050 | [`studies/platform/governance/compliance-streaming-ha.md`](../studies/platform/governance/compliance-streaming-ha.md)                                                           | Spec  | Active |       |
| DOC-RESEARCH-080 | [`studies/platform/governance/cost-anomaly-alerts.md`](../studies/platform/governance/cost-anomaly-alerts.md)                                                                   | Spec  | Active |       |
| DOC-RESEARCH-081 | [`studies/platform/governance/cost-canary-dual-write.md`](../studies/platform/governance/cost-canary-dual-write.md)                                                             | Spec  | Active |       |
| DOC-RESEARCH-082 | [`studies/platform/governance/cost-change-announcements.md`](../studies/platform/governance/cost-change-announcements.md)                                                       | Spec  | Active |       |
| DOC-RESEARCH-083 | [`studies/platform/governance/cost-readme.md`](../studies/platform/governance/cost-readme.md)                                                                                   | Spec  | Active |       |
| DOC-RESEARCH-084 | [`studies/platform/governance/cost-requirements-backlog.md`](../studies/platform/governance/cost-requirements-backlog.md)                                                       | Spec  | Active |       |
| DOC-RESEARCH-085 | [`studies/platform/governance/cost-tier-rules.md`](../studies/platform/governance/cost-tier-rules.md)                                                                           | Spec  | Active |       |
| DOC-RESEARCH-086 | [`studies/platform/governance/cost-workload-classification.md`](../studies/platform/governance/cost-workload-classification.md)                                                 | Spec  | Active |       |
| DOC-RESEARCH-093 | [`studies/platform/governance/delivery-deliverables-closeout.md`](../studies/platform/governance/delivery-deliverables-closeout.md)                                             | Spec  | Active |       |
| DOC-RESEARCH-094 | [`studies/platform/governance/delivery-metrics-risks-cadence.md`](../studies/platform/governance/delivery-metrics-risks-cadence.md)                                             | Spec  | Active |       |
| DOC-RESEARCH-095 | [`studies/platform/governance/delivery-operations-handover.md`](../studies/platform/governance/delivery-operations-handover.md)                                                 | Spec  | Active |       |
| DOC-RESEARCH-096 | [`studies/platform/governance/delivery-pilot-launch.md`](../studies/platform/governance/delivery-pilot-launch.md)                                                               | Spec  | Active |       |
| DOC-RESEARCH-097 | [`studies/platform/governance/delivery-readme.md`](../studies/platform/governance/delivery-readme.md)                                                                           | Spec  | Active |       |
| DOC-RESEARCH-098 | [`studies/platform/governance/delivery-training-enablement.md`](../studies/platform/governance/delivery-training-enablement.md)                                                 | Spec  | Active |       |
| DOC-RESEARCH-248 | [`studies/platform/governance/executive-summary.md`](../studies/platform/governance/executive-summary.md)                                                                       | Spec  | Active |       |
| DOC-RESEARCH-058 | [`studies/platform/governance/observability-anomaly-self-healing.md`](../studies/platform/governance/observability-anomaly-self-healing.md)                                     | Spec  | Active |       |
| DOC-RESEARCH-059 | [`studies/platform/governance/observability-caching-nearline.md`](../studies/platform/governance/observability-caching-nearline.md)                                             | Spec  | Active |       |
| DOC-RESEARCH-060 | [`studies/platform/governance/observability-chaos-drills.md`](../studies/platform/governance/observability-chaos-drills.md)                                                     | Spec  | Active |       |
| DOC-RESEARCH-061 | [`studies/platform/governance/observability-data-map-sync.md`](../studies/platform/governance/observability-data-map-sync.md)                                                   | Spec  | Active |       |
| DOC-RESEARCH-062 | [`studies/platform/governance/observability-feature-model-monitoring.md`](../studies/platform/governance/observability-feature-model-monitoring.md)                             | Spec  | Active |       |
| DOC-RESEARCH-063 | [`studies/platform/governance/observability-readme.md`](../studies/platform/governance/observability-readme.md)                                                                 | Spec  | Active |       |
| DOC-RESEARCH-064 | [`studies/platform/governance/observability-schema-registry.md`](../studies/platform/governance/observability-schema-registry.md)                                               | Spec  | Active |       |
| DOC-RESEARCH-065 | [`studies/platform/governance/observability-security-baseline.md`](../studies/platform/governance/observability-security-baseline.md)                                           | Spec  | Active |       |
| DOC-RESEARCH-066 | [`studies/platform/governance/observability-sla-metrics.md`](../studies/platform/governance/observability-sla-metrics.md)                                                       | Spec  | Active |       |
| DOC-RESEARCH-067 | [`studies/platform/governance/observability-tenant-onboarding.md`](../studies/platform/governance/observability-tenant-onboarding.md)                                           | Spec  | Active |       |
| DOC-RESEARCH-015 | [`studies/platform/governance/operations-drill-checklist.md`](../studies/platform/governance/operations-drill-checklist.md)                                                     | Spec  | Active |       |
| DOC-RESEARCH-016 | [`studies/platform/governance/operations-flow-control.md`](../studies/platform/governance/operations-flow-control.md)                                                           | Spec  | Active |       |
| DOC-RESEARCH-017 | [`studies/platform/governance/operations-health-alerts.md`](../studies/platform/governance/operations-health-alerts.md)                                                         | Spec  | Active |       |
| DOC-RESEARCH-018 | [`studies/platform/governance/operations-health-score.md`](../studies/platform/governance/operations-health-score.md)                                                           | Spec  | Active |       |
| DOC-RESEARCH-019 | [`studies/platform/governance/operations-incident-escalation.md`](../studies/platform/governance/operations-incident-escalation.md)                                             | Spec  | Active |       |
| DOC-RESEARCH-020 | [`studies/platform/governance/operations-metric-definitions.md`](../studies/platform/governance/operations-metric-definitions.md)                                               | Spec  | Active |       |
| DOC-RESEARCH-021 | [`studies/platform/governance/operations-readme.md`](../studies/platform/governance/operations-readme.md)                                                                       | Spec  | Active |       |
| DOC-RESEARCH-022 | [`studies/platform/governance/operations-risk-monitoring.md`](../studies/platform/governance/operations-risk-monitoring.md)                                                     | Spec  | Active |       |
| DOC-RESEARCH-023 | [`studies/platform/governance/operations-runbook-template.md`](../studies/platform/governance/operations-runbook-template.md)                                                   | Spec  | Active |       |
| DOC-RESEARCH-001 | [`studies/platform/governance/products-batch.md`](../studies/platform/governance/products-batch.md)                                                                             | Spec  | Active |       |
| DOC-RESEARCH-002 | [`studies/platform/governance/products-consumer-mapping.md`](../studies/platform/governance/products-consumer-mapping.md)                                                       | Spec  | Active |       |
| DOC-RESEARCH-003 | [`studies/platform/governance/products-data-map-entity.md`](../studies/platform/governance/products-data-map-entity.md)                                                         | Spec  | Active |       |
| DOC-RESEARCH-004 | [`studies/platform/governance/products-e2e-example.md`](../studies/platform/governance/products-e2e-example.md)                                                                 | Spec  | Active |       |
| DOC-RESEARCH-005 | [`studies/platform/governance/products-hot-path.md`](../studies/platform/governance/products-hot-path.md)                                                                       | Spec  | Active |       |
| DOC-RESEARCH-006 | [`studies/platform/governance/products-pit-semantics.md`](../studies/platform/governance/products-pit-semantics.md)                                                             | Spec  | Active |       |
| DOC-RESEARCH-007 | [`studies/platform/governance/products-readme.md`](../studies/platform/governance/products-readme.md)                                                                           | Spec  | Active |       |
| DOC-RESEARCH-008 | [`studies/platform/governance/quality-ingest-matrix.md`](../studies/platform/governance/quality-ingest-matrix.md)                                                               | Spec  | Active |       |
| DOC-RESEARCH-009 | [`studies/platform/governance/quality-lineage-events.md`](../studies/platform/governance/quality-lineage-events.md)                                                             | Spec  | Active |       |
| DOC-RESEARCH-010 | [`studies/platform/governance/quality-naming-versioning.md`](../studies/platform/governance/quality-naming-versioning.md)                                                       | Spec  | Active |       |
| DOC-RESEARCH-011 | [`studies/platform/governance/quality-quality-drift.md`](../studies/platform/governance/quality-quality-drift.md)                                                               | Spec  | Active |       |
| DOC-RESEARCH-012 | [`studies/platform/governance/quality-quality-gates.md`](../studies/platform/governance/quality-quality-gates.md)                                                               | Spec  | Active |       |
| DOC-RESEARCH-013 | [`studies/platform/governance/quality-readme.md`](../studies/platform/governance/quality-readme.md)                                                                             | Spec  | Active |       |
| DOC-RESEARCH-014 | [`studies/platform/governance/quality-research-prod-consistency.md`](../studies/platform/governance/quality-research-prod-consistency.md)                                       | Spec  | Active |       |
| DOC-RESEARCH-099 | [`studies/platform/governance/references-glossary.md`](../studies/platform/governance/references-glossary.md)                                                                   | Spec  | Active |       |
| DOC-RESEARCH-100 | [`studies/platform/governance/references-readme.md`](../studies/platform/governance/references-readme.md)                                                                       | Spec  | Active |       |
| DOC-RESEARCH-024 | [`studies/platform/governance/release-billing-capacity.md`](../studies/platform/governance/release-billing-capacity.md)                                                         | Spec  | Active |       |
| DOC-RESEARCH-025 | [`studies/platform/governance/release-cost-attribution.md`](../studies/platform/governance/release-cost-attribution.md)                                                         | Spec  | Active |       |
| DOC-RESEARCH-026 | [`studies/platform/governance/release-delivery-package.md`](../studies/platform/governance/release-delivery-package.md)                                                         | Spec  | Active |       |
| DOC-RESEARCH-027 | [`studies/platform/governance/release-maturity.md`](../studies/platform/governance/release-maturity.md)                                                                         | Spec  | Active |       |
| DOC-RESEARCH-028 | [`studies/platform/governance/release-performance-replay.md`](../studies/platform/governance/release-performance-replay.md)                                                     | Spec  | Active |       |
| DOC-RESEARCH-029 | [`studies/platform/governance/release-readme.md`](../studies/platform/governance/release-readme.md)                                                                             | Spec  | Active |       |
| DOC-RESEARCH-030 | [`studies/platform/governance/release-release-acceptance.md`](../studies/platform/governance/release-release-acceptance.md)                                                     | Spec  | Active |       |
| DOC-RESEARCH-031 | [`studies/platform/governance/release-replay-orchestration.md`](../studies/platform/governance/release-replay-orchestration.md)                                                 | Spec  | Active |       |
| DOC-RESEARCH-038 | [`studies/platform/governance/sla-change-impact.md`](../studies/platform/governance/sla-change-impact.md)                                                                       | Spec  | Active |       |
| DOC-RESEARCH-039 | [`studies/platform/governance/sla-data-map-fields.md`](../studies/platform/governance/sla-data-map-fields.md)                                                                   | Spec  | Active |       |
| DOC-RESEARCH-040 | [`studies/platform/governance/sla-readme.md`](../studies/platform/governance/sla-readme.md)                                                                                     | Spec  | Active |       |
| DOC-RESEARCH-041 | [`studies/platform/governance/sla-sla-baselines.md`](../studies/platform/governance/sla-sla-baselines.md)                                                                       | Spec  | Active |       |
| DOC-RESEARCH-042 | [`studies/platform/governance/sla-sla-contracts.md`](../studies/platform/governance/sla-sla-contracts.md)                                                                       | Spec  | Active |       |
| DOC-RESEARCH-043 | [`studies/platform/governance/sla-trading-sessions.md`](../studies/platform/governance/sla-trading-sessions.md)                                                                 | Spec  | Active |       |
| DOC-RESEARCH-044 | [`studies/platform/governance/sla-vendor-failover.md`](../studies/platform/governance/sla-vendor-failover.md)                                                                   | Spec  | Active |       |
| DOC-RESEARCH-252 | [`studies/platform/index.md`](../studies/platform/index.md)                                                                                                                     | Spec  | Active |       |
| DOC-RESEARCH-256 | [`studies/us-equity-stat-arb/data-subproject/us-equity-stat-arb-data-subproject-cn.md`](../studies/us-equity-stat-arb/data-subproject/us-equity-stat-arb-data-subproject-cn.md) | Spec  | Active |       |
| DOC-RESEARCH-257 | [`studies/us-equity-stat-arb/us-equity-stat-arb-execution-plan-cn.md`](../studies/us-equity-stat-arb/us-equity-stat-arb-execution-plan-cn.md)                                   | Spec  | Active |       |
| DOC-RESEARCH-258 | [`studies/us-equity-stat-arb/us-equity-stat-arb-master-doc-cn.md`](../studies/us-equity-stat-arb/us-equity-stat-arb-master-doc-cn.md)                                           | Spec  | Active |       |
| DOC-RESEARCH-259 | [`studies/us-equity-stat-arb/us-equity-stat-arb-planning-brief-cn.md`](../studies/us-equity-stat-arb/us-equity-stat-arb-planning-brief-cn.md)                                   | Spec  | Active |       |
| DOC-RESEARCH-260 | [`studies/us-equity-stat-arb/us-equity-stat-arb-report-cn.md`](../studies/us-equity-stat-arb/us-equity-stat-arb-report-cn.md)                                                   | Spec  | Active |       |
| DOC-RESEARCH-261 | [`studies/vendors/dolphindb/README.md`](../studies/vendors/dolphindb/README.md)                                                                                                 | Index | Active |       |
| DOC-RESEARCH-230 | [`studies/vendors/dolphindb/diagnostics-capacity.md`](../studies/vendors/dolphindb/diagnostics-capacity.md)                                                                     | Spec  | Active |       |
| DOC-RESEARCH-231 | [`studies/vendors/dolphindb/diagnostics-import-throughput.md`](../studies/vendors/dolphindb/diagnostics-import-throughput.md)                                                   | Spec  | Active |       |
| DOC-RESEARCH-232 | [`studies/vendors/dolphindb/diagnostics-multi-model-mapping.md`](../studies/vendors/dolphindb/diagnostics-multi-model-mapping.md)                                               | Spec  | Active |       |
| DOC-RESEARCH-233 | [`studies/vendors/dolphindb/diagnostics-perf-profiling.md`](../studies/vendors/dolphindb/diagnostics-perf-profiling.md)                                                         | Spec  | Active |       |
| DOC-RESEARCH-234 | [`studies/vendors/dolphindb/diagnostics-readme.md`](../studies/vendors/dolphindb/diagnostics-readme.md)                                                                         | Spec  | Active |       |
| DOC-RESEARCH-235 | [`studies/vendors/dolphindb/diagnostics-script-versioning.md`](../studies/vendors/dolphindb/diagnostics-script-versioning.md)                                                   | Spec  | Active |       |
| DOC-RESEARCH-236 | [`studies/vendors/dolphindb/diagnostics-streaming-cep.md`](../studies/vendors/dolphindb/diagnostics-streaming-cep.md)                                                           | Spec  | Active |       |
| DOC-RESEARCH-249 | [`studies/vendors/dolphindb/executive-summary.md`](../studies/vendors/dolphindb/executive-summary.md)                                                                           | Spec  | Active |       |
| DOC-RESEARCH-225 | [`studies/vendors/dolphindb/export-downstream-consumption.md`](../studies/vendors/dolphindb/export-downstream-consumption.md)                                                   | Spec  | Active |       |
| DOC-RESEARCH-226 | [`studies/vendors/dolphindb/export-exchange-formats.md`](../studies/vendors/dolphindb/export-exchange-formats.md)                                                               | Spec  | Active |       |
| DOC-RESEARCH-227 | [`studies/vendors/dolphindb/export-governance-templates-note.md`](../studies/vendors/dolphindb/export-governance-templates-note.md)                                             | Spec  | Active |       |
| DOC-RESEARCH-228 | [`studies/vendors/dolphindb/export-readme.md`](../studies/vendors/dolphindb/export-readme.md)                                                                                   | Spec  | Active |       |
| DOC-RESEARCH-229 | [`studies/vendors/dolphindb/export-training-data.md`](../studies/vendors/dolphindb/export-training-data.md)                                                                     | Spec  | Active |       |
| DOC-RESEARCH-101 | [`studies/vendors/dolphindb/fit-assessment-assessment.md`](../studies/vendors/dolphindb/fit-assessment-assessment.md)                                                           | Spec  | Active |       |
| DOC-RESEARCH-102 | [`studies/vendors/dolphindb/fit-assessment-capabilities.md`](../studies/vendors/dolphindb/fit-assessment-capabilities.md)                                                       | Spec  | Active |       |
| DOC-RESEARCH-103 | [`studies/vendors/dolphindb/fit-assessment-compatibility-risks.md`](../studies/vendors/dolphindb/fit-assessment-compatibility-risks.md)                                         | Spec  | Active |       |
| DOC-RESEARCH-104 | [`studies/vendors/dolphindb/fit-assessment-overview.md`](../studies/vendors/dolphindb/fit-assessment-overview.md)                                                               | Spec  | Active |       |
| DOC-RESEARCH-105 | [`studies/vendors/dolphindb/fit-assessment-readme.md`](../studies/vendors/dolphindb/fit-assessment-readme.md)                                                                   | Spec  | Active |       |
| DOC-RESEARCH-106 | [`studies/vendors/dolphindb/fit-assessment-release-highlights.md`](../studies/vendors/dolphindb/fit-assessment-release-highlights.md)                                           | Spec  | Active |       |
| DOC-RESEARCH-107 | [`studies/vendors/dolphindb/fit-assessment-sdk-plugins.md`](../studies/vendors/dolphindb/fit-assessment-sdk-plugins.md)                                                         | Spec  | Active |       |
| DOC-RESEARCH-108 | [`studies/vendors/dolphindb/fit-assessment-streaming-batch.md`](../studies/vendors/dolphindb/fit-assessment-streaming-batch.md)                                                 | Spec  | Active |       |
| DOC-RESEARCH-109 | [`studies/vendors/dolphindb/fit-assessment-version-facts.md`](../studies/vendors/dolphindb/fit-assessment-version-facts.md)                                                     | Spec  | Active |       |
| DOC-RESEARCH-210 | [`studies/vendors/dolphindb/integration-alignment-di-effect.md`](../studies/vendors/dolphindb/integration-alignment-di-effect.md)                                               | Spec  | Active |       |
| DOC-RESEARCH-129 | [`studies/vendors/dolphindb/integration-architecture.md`](../studies/vendors/dolphindb/integration-architecture.md)                                                             | Spec  | Active |       |
| DOC-RESEARCH-211 | [`studies/vendors/dolphindb/integration-catalog-security.md`](../studies/vendors/dolphindb/integration-catalog-security.md)                                                     | Spec  | Active |       |
| DOC-RESEARCH-130 | [`studies/vendors/dolphindb/integration-data-models.md`](../studies/vendors/dolphindb/integration-data-models.md)                                                               | Spec  | Active |       |
| DOC-RESEARCH-131 | [`studies/vendors/dolphindb/integration-decision-matrices.md`](../studies/vendors/dolphindb/integration-decision-matrices.md)                                                   | Spec  | Active |       |
| DOC-RESEARCH-132 | [`studies/vendors/dolphindb/integration-ecosystem.md`](../studies/vendors/dolphindb/integration-ecosystem.md)                                                                   | Spec  | Active |       |
| DOC-RESEARCH-212 | [`studies/vendors/dolphindb/integration-end-to-end-path.md`](../studies/vendors/dolphindb/integration-end-to-end-path.md)                                                       | Spec  | Active |       |
| DOC-RESEARCH-133 | [`studies/vendors/dolphindb/integration-integration-map.md`](../studies/vendors/dolphindb/integration-integration-map.md)                                                       | Spec  | Active |       |
| DOC-RESEARCH-213 | [`studies/vendors/dolphindb/integration-ops-checklists.md`](../studies/vendors/dolphindb/integration-ops-checklists.md)                                                         | Spec  | Active |       |
| DOC-RESEARCH-134 | [`studies/vendors/dolphindb/integration-performance-security.md`](../studies/vendors/dolphindb/integration-performance-security.md)                                             | Spec  | Active |       |
| DOC-RESEARCH-214 | [`studies/vendors/dolphindb/integration-promotion-checklist.md`](../studies/vendors/dolphindb/integration-promotion-checklist.md)                                               | Spec  | Active |       |
| DOC-RESEARCH-250 | [`studies/vendors/dolphindb/integration-readme-03.md`](../studies/vendors/dolphindb/integration-readme-03.md)                                                                   | Spec  | Active |       |
| DOC-RESEARCH-251 | [`studies/vendors/dolphindb/integration-readme-11.md`](../studies/vendors/dolphindb/integration-readme-11.md)                                                                   | Spec  | Active |       |
| DOC-RESEARCH-136 | [`studies/vendors/dolphindb/integration-roadmap-acceptance.md`](../studies/vendors/dolphindb/integration-roadmap-acceptance.md)                                                 | Spec  | Active |       |
| DOC-RESEARCH-137 | [`studies/vendors/dolphindb/integration-streaming-patterns.md`](../studies/vendors/dolphindb/integration-streaming-patterns.md)                                                 | Spec  | Active |       |
| DOC-RESEARCH-199 | [`studies/vendors/dolphindb/monitoring-capacity-estimation.md`](../studies/vendors/dolphindb/monitoring-capacity-estimation.md)                                                 | Spec  | Active |       |
| DOC-RESEARCH-200 | [`studies/vendors/dolphindb/monitoring-dashboard.md`](../studies/vendors/dolphindb/monitoring-dashboard.md)                                                                     | Spec  | Active |       |
| DOC-RESEARCH-201 | [`studies/vendors/dolphindb/monitoring-domain-dictionary.md`](../studies/vendors/dolphindb/monitoring-domain-dictionary.md)                                                     | Spec  | Active |       |
| DOC-RESEARCH-202 | [`studies/vendors/dolphindb/monitoring-interface-contracts.md`](../studies/vendors/dolphindb/monitoring-interface-contracts.md)                                                 | Spec  | Active |       |
| DOC-RESEARCH-203 | [`studies/vendors/dolphindb/monitoring-multi-cluster-collab.md`](../studies/vendors/dolphindb/monitoring-multi-cluster-collab.md)                                               | Spec  | Active |       |
| DOC-RESEARCH-204 | [`studies/vendors/dolphindb/monitoring-ops-scripts.md`](../studies/vendors/dolphindb/monitoring-ops-scripts.md)                                                                 | Spec  | Active |       |
| DOC-RESEARCH-205 | [`studies/vendors/dolphindb/monitoring-partition-tuning.md`](../studies/vendors/dolphindb/monitoring-partition-tuning.md)                                                       | Spec  | Active |       |
| DOC-RESEARCH-206 | [`studies/vendors/dolphindb/monitoring-readme.md`](../studies/vendors/dolphindb/monitoring-readme.md)                                                                           | Spec  | Active |       |
| DOC-RESEARCH-207 | [`studies/vendors/dolphindb/monitoring-regression-scenarios.md`](../studies/vendors/dolphindb/monitoring-regression-scenarios.md)                                               | Spec  | Active |       |
| DOC-RESEARCH-208 | [`studies/vendors/dolphindb/monitoring-release-mechanism.md`](../studies/vendors/dolphindb/monitoring-release-mechanism.md)                                                     | Spec  | Active |       |
| DOC-RESEARCH-209 | [`studies/vendors/dolphindb/monitoring-resource-governance.md`](../studies/vendors/dolphindb/monitoring-resource-governance.md)                                                 | Spec  | Active |       |
| DOC-RESEARCH-182 | [`studies/vendors/dolphindb/operations-delivery-flow.md`](../studies/vendors/dolphindb/operations-delivery-flow.md)                                                             | Spec  | Active |       |
| DOC-RESEARCH-183 | [`studies/vendors/dolphindb/operations-ingest-standardization.md`](../studies/vendors/dolphindb/operations-ingest-standardization.md)                                           | Spec  | Active |       |
| DOC-RESEARCH-184 | [`studies/vendors/dolphindb/operations-metadata-isolation.md`](../studies/vendors/dolphindb/operations-metadata-isolation.md)                                                   | Spec  | Active |       |
| DOC-RESEARCH-185 | [`studies/vendors/dolphindb/operations-productization-service.md`](../studies/vendors/dolphindb/operations-productization-service.md)                                           | Spec  | Active |       |
| DOC-RESEARCH-186 | [`studies/vendors/dolphindb/operations-readme.md`](../studies/vendors/dolphindb/operations-readme.md)                                                                           | Spec  | Active |       |
| DOC-RESEARCH-187 | [`studies/vendors/dolphindb/operations-release-management.md`](../studies/vendors/dolphindb/operations-release-management.md)                                                   | Spec  | Active |       |
| DOC-RESEARCH-188 | [`studies/vendors/dolphindb/operations-runbook.md`](../studies/vendors/dolphindb/operations-runbook.md)                                                                         | Spec  | Active |       |
| DOC-RESEARCH-189 | [`studies/vendors/dolphindb/operations-schema-evolution.md`](../studies/vendors/dolphindb/operations-schema-evolution.md)                                                       | Spec  | Active |       |
| DOC-RESEARCH-190 | [`studies/vendors/dolphindb/operations-sli-slo.md`](../studies/vendors/dolphindb/operations-sli-slo.md)                                                                         | Spec  | Active |       |
| DOC-RESEARCH-176 | [`studies/vendors/dolphindb/optimization-patch-backfill.md`](../studies/vendors/dolphindb/optimization-patch-backfill.md)                                                       | Spec  | Active |       |
| DOC-RESEARCH-177 | [`studies/vendors/dolphindb/optimization-performance-tuning.md`](../studies/vendors/dolphindb/optimization-performance-tuning.md)                                               | Spec  | Active |       |
| DOC-RESEARCH-178 | [`studies/vendors/dolphindb/optimization-pit-cdc.md`](../studies/vendors/dolphindb/optimization-pit-cdc.md)                                                                     | Spec  | Active |       |
| DOC-RESEARCH-179 | [`studies/vendors/dolphindb/optimization-query-optimization.md`](../studies/vendors/dolphindb/optimization-query-optimization.md)                                               | Spec  | Active |       |
| DOC-RESEARCH-180 | [`studies/vendors/dolphindb/optimization-readme.md`](../studies/vendors/dolphindb/optimization-readme.md)                                                                       | Spec  | Active |       |
| DOC-RESEARCH-181 | [`studies/vendors/dolphindb/optimization-subscription-fault-tolerance.md`](../studies/vendors/dolphindb/optimization-subscription-fault-tolerance.md)                           | Spec  | Active |       |
| DOC-RESEARCH-138 | [`studies/vendors/dolphindb/phase-execution-phase0-assess.md`](../studies/vendors/dolphindb/phase-execution-phase0-assess.md)                                                   | Spec  | Active |       |
| DOC-RESEARCH-139 | [`studies/vendors/dolphindb/phase-execution-phase1-evidence.md`](../studies/vendors/dolphindb/phase-execution-phase1-evidence.md)                                               | Spec  | Active |       |
| DOC-RESEARCH-140 | [`studies/vendors/dolphindb/phase-execution-phase1-execution.md`](../studies/vendors/dolphindb/phase-execution-phase1-execution.md)                                             | Spec  | Active |       |
| DOC-RESEARCH-141 | [`studies/vendors/dolphindb/phase-execution-phase1-poc.md`](../studies/vendors/dolphindb/phase-execution-phase1-poc.md)                                                         | Spec  | Active |       |
| DOC-RESEARCH-142 | [`studies/vendors/dolphindb/phase-execution-phase2-pilot.md`](../studies/vendors/dolphindb/phase-execution-phase2-pilot.md)                                                     | Spec  | Active |       |
| DOC-RESEARCH-143 | [`studies/vendors/dolphindb/phase-execution-phase3-scale.md`](../studies/vendors/dolphindb/phase-execution-phase3-scale.md)                                                     | Spec  | Active |       |
| DOC-RESEARCH-144 | [`studies/vendors/dolphindb/phase-execution-phase4-optimize.md`](../studies/vendors/dolphindb/phase-execution-phase4-optimize.md)                                               | Spec  | Active |       |
| DOC-RESEARCH-145 | [`studies/vendors/dolphindb/phase-execution-readme.md`](../studies/vendors/dolphindb/phase-execution-readme.md)                                                                 | Spec  | Active |       |
| DOC-RESEARCH-146 | [`studies/vendors/dolphindb/phase-execution-roadmap.md`](../studies/vendors/dolphindb/phase-execution-roadmap.md)                                                               | Spec  | Active |       |
| DOC-RESEARCH-110 | [`studies/vendors/dolphindb/poc-planning-acceptance-metrics.md`](../studies/vendors/dolphindb/poc-planning-acceptance-metrics.md)                                               | Spec  | Active |       |
| DOC-RESEARCH-111 | [`studies/vendors/dolphindb/poc-planning-batch-stream-script.md`](../studies/vendors/dolphindb/poc-planning-batch-stream-script.md)                                             | Spec  | Active |       |
| DOC-RESEARCH-112 | [`studies/vendors/dolphindb/poc-planning-evidence-pack.md`](../studies/vendors/dolphindb/poc-planning-evidence-pack.md)                                                         | Spec  | Active |       |
| DOC-RESEARCH-113 | [`studies/vendors/dolphindb/poc-planning-execution-cadence.md`](../studies/vendors/dolphindb/poc-planning-execution-cadence.md)                                                 | Spec  | Active |       |
| DOC-RESEARCH-114 | [`studies/vendors/dolphindb/poc-planning-forward-plan.md`](../studies/vendors/dolphindb/poc-planning-forward-plan.md)                                                           | Spec  | Active |       |
| DOC-RESEARCH-115 | [`studies/vendors/dolphindb/poc-planning-l1-checklist.md`](../studies/vendors/dolphindb/poc-planning-l1-checklist.md)                                                           | Spec  | Active |       |
| DOC-RESEARCH-116 | [`studies/vendors/dolphindb/poc-planning-learning-path.md`](../studies/vendors/dolphindb/poc-planning-learning-path.md)                                                         | Spec  | Active |       |
| DOC-RESEARCH-117 | [`studies/vendors/dolphindb/poc-planning-load-test-script.md`](../studies/vendors/dolphindb/poc-planning-load-test-script.md)                                                   | Spec  | Active |       |
| DOC-RESEARCH-118 | [`studies/vendors/dolphindb/poc-planning-readme.md`](../studies/vendors/dolphindb/poc-planning-readme.md)                                                                       | Spec  | Active |       |
| DOC-RESEARCH-119 | [`studies/vendors/dolphindb/poc-planning-source-onboarding.md`](../studies/vendors/dolphindb/poc-planning-source-onboarding.md)                                                 | Spec  | Active |       |
| DOC-RESEARCH-120 | [`studies/vendors/dolphindb/poc-planning-strategy-batch-stream.md`](../studies/vendors/dolphindb/poc-planning-strategy-batch-stream.md)                                         | Spec  | Active |       |
| DOC-RESEARCH-121 | [`studies/vendors/dolphindb/poc-planning-strategy-ecosystem.md`](../studies/vendors/dolphindb/poc-planning-strategy-ecosystem.md)                                               | Spec  | Active |       |
| DOC-RESEARCH-122 | [`studies/vendors/dolphindb/poc-planning-strategy-engine.md`](../studies/vendors/dolphindb/poc-planning-strategy-engine.md)                                                     | Spec  | Active |       |
| DOC-RESEARCH-123 | [`studies/vendors/dolphindb/poc-planning-strategy-modeling.md`](../studies/vendors/dolphindb/poc-planning-strategy-modeling.md)                                                 | Spec  | Active |       |
| DOC-RESEARCH-124 | [`studies/vendors/dolphindb/poc-planning-strategy-pipeline.md`](../studies/vendors/dolphindb/poc-planning-strategy-pipeline.md)                                                 | Spec  | Active |       |
| DOC-RESEARCH-125 | [`studies/vendors/dolphindb/poc-planning-strategy-roadmap.md`](../studies/vendors/dolphindb/poc-planning-strategy-roadmap.md)                                                   | Spec  | Active |       |
| DOC-RESEARCH-126 | [`studies/vendors/dolphindb/poc-planning-templates-ddl.md`](../studies/vendors/dolphindb/poc-planning-templates-ddl.md)                                                         | Spec  | Active |       |
| DOC-RESEARCH-127 | [`studies/vendors/dolphindb/poc-planning-test-matrix.md`](../studies/vendors/dolphindb/poc-planning-test-matrix.md)                                                             | Spec  | Active |       |
| DOC-RESEARCH-128 | [`studies/vendors/dolphindb/poc-planning-validation-plan.md`](../studies/vendors/dolphindb/poc-planning-validation-plan.md)                                                     | Spec  | Active |       |
| DOC-RESEARCH-237 | [`studies/vendors/dolphindb/references-conclusion.md`](../studies/vendors/dolphindb/references-conclusion.md)                                                                   | Spec  | Active |       |
| DOC-RESEARCH-238 | [`studies/vendors/dolphindb/references-config-baselines.md`](../studies/vendors/dolphindb/references-config-baselines.md)                                                       | Spec  | Active |       |
| DOC-RESEARCH-239 | [`studies/vendors/dolphindb/references-glossary.md`](../studies/vendors/dolphindb/references-glossary.md)                                                                       | Spec  | Active |       |
| DOC-RESEARCH-240 | [`studies/vendors/dolphindb/references-pitfalls.md`](../studies/vendors/dolphindb/references-pitfalls.md)                                                                       | Spec  | Active |       |
| DOC-RESEARCH-241 | [`studies/vendors/dolphindb/references-query-isolation.md`](../studies/vendors/dolphindb/references-query-isolation.md)                                                         | Spec  | Active |       |
| DOC-RESEARCH-242 | [`studies/vendors/dolphindb/references-readme.md`](../studies/vendors/dolphindb/references-readme.md)                                                                           | Spec  | Active |       |
| DOC-RESEARCH-243 | [`studies/vendors/dolphindb/references-ssot-promotion.md`](../studies/vendors/dolphindb/references-ssot-promotion.md)                                                           | Spec  | Active |       |
| DOC-RESEARCH-216 | [`studies/vendors/dolphindb/scale-assumptions.md`](../studies/vendors/dolphindb/scale-assumptions.md)                                                                           | Spec  | Active |       |
| DOC-RESEARCH-217 | [`studies/vendors/dolphindb/scale-cost-ops-governance.md`](../studies/vendors/dolphindb/scale-cost-ops-governance.md)                                                           | Spec  | Active |       |
| DOC-RESEARCH-218 | [`studies/vendors/dolphindb/scale-environment-release.md`](../studies/vendors/dolphindb/scale-environment-release.md)                                                           | Spec  | Active |       |
| DOC-RESEARCH-219 | [`studies/vendors/dolphindb/scale-index-late-data.md`](../studies/vendors/dolphindb/scale-index-late-data.md)                                                                   | Spec  | Active |       |
| DOC-RESEARCH-220 | [`studies/vendors/dolphindb/scale-multi-asset-models.md`](../studies/vendors/dolphindb/scale-multi-asset-models.md)                                                             | Spec  | Active |       |
| DOC-RESEARCH-221 | [`studies/vendors/dolphindb/scale-multi-market-dr.md`](../studies/vendors/dolphindb/scale-multi-market-dr.md)                                                                   | Spec  | Active |       |
| DOC-RESEARCH-222 | [`studies/vendors/dolphindb/scale-readme.md`](../studies/vendors/dolphindb/scale-readme.md)                                                                                     | Spec  | Active |       |
| DOC-RESEARCH-223 | [`studies/vendors/dolphindb/scale-scale-out-strategy.md`](../studies/vendors/dolphindb/scale-scale-out-strategy.md)                                                             | Spec  | Active |       |
| DOC-RESEARCH-224 | [`studies/vendors/dolphindb/scale-sla-budget-gates.md`](../studies/vendors/dolphindb/scale-sla-budget-gates.md)                                                                 | Spec  | Active |       |
| DOC-RESEARCH-191 | [`studies/vendors/dolphindb/services-audit-isolation.md`](../studies/vendors/dolphindb/services-audit-isolation.md)                                                             | Spec  | Active |       |
| DOC-RESEARCH-192 | [`studies/vendors/dolphindb/services-contracts-versioning.md`](../studies/vendors/dolphindb/services-contracts-versioning.md)                                                   | Spec  | Active |       |
| DOC-RESEARCH-193 | [`studies/vendors/dolphindb/services-people-improvement.md`](../studies/vendors/dolphindb/services-people-improvement.md)                                                       | Spec  | Active |       |
| DOC-RESEARCH-194 | [`studies/vendors/dolphindb/services-quality-dictionary.md`](../studies/vendors/dolphindb/services-quality-dictionary.md)                                                       | Spec  | Active |       |
| DOC-RESEARCH-195 | [`studies/vendors/dolphindb/services-readme.md`](../studies/vendors/dolphindb/services-readme.md)                                                                               | Spec  | Active |       |
| DOC-RESEARCH-196 | [`studies/vendors/dolphindb/services-service-interfaces.md`](../studies/vendors/dolphindb/services-service-interfaces.md)                                                       | Spec  | Active |       |
| DOC-RESEARCH-197 | [`studies/vendors/dolphindb/services-serving-views.md`](../studies/vendors/dolphindb/services-serving-views.md)                                                                 | Spec  | Active |       |
| DOC-RESEARCH-198 | [`studies/vendors/dolphindb/services-testing-gates.md`](../studies/vendors/dolphindb/services-testing-gates.md)                                                                 | Spec  | Active |       |
| DOC-RESEARCH-147 | [`studies/vendors/dolphindb/technical-acceptance-optimizations.md`](../studies/vendors/dolphindb/technical-acceptance-optimizations.md)                                         | Spec  | Active |       |
| DOC-RESEARCH-148 | [`studies/vendors/dolphindb/technical-baseline-load-test.md`](../studies/vendors/dolphindb/technical-baseline-load-test.md)                                                     | Spec  | Active |       |
| DOC-RESEARCH-149 | [`studies/vendors/dolphindb/technical-canary-rollback.md`](../studies/vendors/dolphindb/technical-canary-rollback.md)                                                           | Spec  | Active |       |
| DOC-RESEARCH-150 | [`studies/vendors/dolphindb/technical-capacity-baselines.md`](../studies/vendors/dolphindb/technical-capacity-baselines.md)                                                     | Spec  | Active |       |
| DOC-RESEARCH-151 | [`studies/vendors/dolphindb/technical-consistency-quality.md`](../studies/vendors/dolphindb/technical-consistency-quality.md)                                                   | Spec  | Active |       |
| DOC-RESEARCH-152 | [`studies/vendors/dolphindb/technical-execution-checklist.md`](../studies/vendors/dolphindb/technical-execution-checklist.md)                                                   | Spec  | Active |       |
| DOC-RESEARCH-153 | [`studies/vendors/dolphindb/technical-lifecycle-tiers.md`](../studies/vendors/dolphindb/technical-lifecycle-tiers.md)                                                           | Spec  | Active |       |
| DOC-RESEARCH-154 | [`studies/vendors/dolphindb/technical-observability-alerting.md`](../studies/vendors/dolphindb/technical-observability-alerting.md)                                             | Spec  | Active |       |
| DOC-RESEARCH-155 | [`studies/vendors/dolphindb/technical-org-raci.md`](../studies/vendors/dolphindb/technical-org-raci.md)                                                                         | Spec  | Active |       |
| DOC-RESEARCH-156 | [`studies/vendors/dolphindb/technical-readme.md`](../studies/vendors/dolphindb/technical-readme.md)                                                                             | Spec  | Active |       |
| DOC-RESEARCH-157 | [`studies/vendors/dolphindb/technical-reference-blueprint.md`](../studies/vendors/dolphindb/technical-reference-blueprint.md)                                                   | Spec  | Active |       |
| DOC-RESEARCH-158 | [`studies/vendors/dolphindb/technical-reliability-recovery.md`](../studies/vendors/dolphindb/technical-reliability-recovery.md)                                                 | Spec  | Active |       |
| DOC-RESEARCH-159 | [`studies/vendors/dolphindb/technical-risk-migration.md`](../studies/vendors/dolphindb/technical-risk-migration.md)                                                             | Spec  | Active |       |
| DOC-RESEARCH-160 | [`studies/vendors/dolphindb/technical-risks-capacity.md`](../studies/vendors/dolphindb/technical-risks-capacity.md)                                                             | Spec  | Active |       |
| DOC-RESEARCH-161 | [`studies/vendors/dolphindb/technical-schema-script-standards.md`](../studies/vendors/dolphindb/technical-schema-script-standards.md)                                           | Spec  | Active |       |
| DOC-RESEARCH-162 | [`studies/vendors/dolphindb/technical-security-access.md`](../studies/vendors/dolphindb/technical-security-access.md)                                                           | Spec  | Active |       |
| DOC-RESEARCH-163 | [`studies/vendors/dolphindb/technical-tactical-plan.md`](../studies/vendors/dolphindb/technical-tactical-plan.md)                                                               | Spec  | Active |       |
| DOC-RESEARCH-164 | [`studies/vendors/dolphindb/technical-validation-matrix.md`](../studies/vendors/dolphindb/technical-validation-matrix.md)                                                       | Spec  | Active |       |
| DOC-RESEARCH-165 | [`studies/vendors/dolphindb/templates-ddl-cash-corp-actions.md`](../studies/vendors/dolphindb/templates-ddl-cash-corp-actions.md)                                               | Spec  | Active |       |
| DOC-RESEARCH-166 | [`studies/vendors/dolphindb/templates-ddl-risk-nav.md`](../studies/vendors/dolphindb/templates-ddl-risk-nav.md)                                                                 | Spec  | Active |       |
| DOC-RESEARCH-167 | [`studies/vendors/dolphindb/templates-ddl-signals.md`](../studies/vendors/dolphindb/templates-ddl-signals.md)                                                                   | Spec  | Active |       |
| DOC-RESEARCH-168 | [`studies/vendors/dolphindb/templates-load-test-skeleton.md`](../studies/vendors/dolphindb/templates-load-test-skeleton.md)                                                     | Spec  | Active |       |
| DOC-RESEARCH-169 | [`studies/vendors/dolphindb/templates-pipeline-skeleton.md`](../studies/vendors/dolphindb/templates-pipeline-skeleton.md)                                                       | Spec  | Active |       |
| DOC-RESEARCH-170 | [`studies/vendors/dolphindb/templates-query-templates.md`](../studies/vendors/dolphindb/templates-query-templates.md)                                                           | Spec  | Active |       |
| DOC-RESEARCH-171 | [`studies/vendors/dolphindb/templates-readme.md`](../studies/vendors/dolphindb/templates-readme.md)                                                                             | Spec  | Active |       |
| DOC-RESEARCH-172 | [`studies/vendors/dolphindb/templates-stream-engine-examples.md`](../studies/vendors/dolphindb/templates-stream-engine-examples.md)                                             | Spec  | Active |       |
| DOC-RESEARCH-173 | [`studies/vendors/dolphindb/templates-streaming-ddl-core.md`](../studies/vendors/dolphindb/templates-streaming-ddl-core.md)                                                     | Spec  | Active |       |
| DOC-RESEARCH-174 | [`studies/vendors/dolphindb/templates-streaming-quality.md`](../studies/vendors/dolphindb/templates-streaming-quality.md)                                                       | Spec  | Active |       |
| DOC-RESEARCH-175 | [`studies/vendors/dolphindb/templates-streaming-sql-cep.md`](../studies/vendors/dolphindb/templates-streaming-sql-cep.md)                                                       | Spec  | Active |       |
| DOC-RESEARCH-253 | [`studies/vendors/index.md`](../studies/vendors/index.md)                                                                                                                       | Spec  | Active |       |

### Portal

| Doc ID         | Path                                      | Role  | Status | Notes |
| -------------- | ----------------------------------------- | ----- | ------ | ----- |
| DOC-PORTAL-001 | [`portal/README.md`](../portal/README.md) | Index | Active |       |

---

## Version History

| Version | Date       | Summary                                                                                                                         |
| ------- | ---------- | ------------------------------------------------------------------------------------------------------------------------------- |
| 1.0     | 2026-04-17 | Regenerated from [`docs/_meta/registry.toml`](../_meta/registry.toml) and [`docs/_meta/taxonomy.toml`](../_meta/taxonomy.toml). |
