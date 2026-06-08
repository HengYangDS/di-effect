# REGISTRY - Document Registry (SSOT)

- **Last Updated**: 2026-06-08
- **Status**: Active
- **Role**: SSOT registry view
- **Owner**: Architecture Committee
- **Reference map**: [SSOT Index](../README.md)

## Purpose

> **Section Goal**: Provide a single human-readable registry view for SSOT docs.

The canonical machine-readable source of truth is
[`docs/_meta/registry.toml`](../_meta/registry.toml). `REGISTRY.md` is a derived view generated from
that registry and must not be edited by hand.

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
| ONBOARD  | onboarding/           | [`onboarding/doc-structure.md`](../onboarding/doc-structure.md)         |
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
- Prefer linking to canonical files; use [`docs/_meta/redirects.toml`](../_meta/redirects.toml) for
  migration compatibility.
- Status values in this view are derived from the canonical registry records.

---

## Registry

### Repository Root

| Doc ID       | Path                                                                                    | Role  | Status | Notes                                                                        |
| ------------ | --------------------------------------------------------------------------------------- | ----- | ------ | ---------------------------------------------------------------------------- |
| DOC-ROOT-329 | [`README.md`](../README.md)                                                             | Index | Active |                                                                              |
| DOC-ROOT-334 | [`_generated/decision-changelog.md`](../_generated/decision-changelog.md)               | Spec  | Active |                                                                              |
| DOC-ROOT-335 | [`_generated/decision-coverage-matrix.md`](../_generated/decision-coverage-matrix.md)   | Spec  | Active |                                                                              |
| DOC-ROOT-333 | [`_generated/decision-graph.md`](../_generated/decision-graph.md)                       | Spec  | Active |                                                                              |
| DOC-ROOT-331 | [`_generated/governance_mapping.md`](../_generated/governance_mapping.md)               | Spec  | Active | Generated projection; canonical truth remains in source registries and SSOT. |
| DOC-ROOT-328 | [`_generated/quality_tooling_inventory.md`](../_generated/quality_tooling_inventory.md) | Spec  | Active | Generated projection; canonical truth remains in source registries and SSOT. |
| DOC-ROOT-332 | [`_generated/repo_ontology_summary.md`](../_generated/repo_ontology_summary.md)         | Spec  | Active | Generated projection; canonical truth remains in source registries and SSOT. |
| DOC-ROOT-330 | [`_meta/health-report.md`](../_meta/health-report.md)                                   | Spec  | Active | Generated health projection; not a canonical owner surface.                  |
| DOC-ROOT-072 | [`zones/README.md`](../zones/README.md)                                                 | Index | Active | Derived zone navigation view; owner truth stays in linked surfaces.          |

### Architecture

| Doc ID       | Path                                                                                        | Role  | Status | Notes                                                                                                                                  |
| ------------ | ------------------------------------------------------------------------------------------- | ----- | ------ | -------------------------------------------------------------------------------------------------------------------------------------- |
| DOC-ARCH-001 | [`architecture/README.md`](../architecture/README.md)                                       | Index | Active | Derived architecture reading surface; canonical truth remains in Tao, OpenSpec, ADR, DEC, package source, and package README surfaces. |
| DOC-ARCH-008 | [`architecture/architecture-layers.md`](../architecture/architecture-layers.md)             | Spec  | Active | Derived architecture reading surface; canonical truth remains in Tao, OpenSpec, ADR, DEC, package source, and package README surfaces. |
| DOC-ARCH-012 | [`architecture/framework-overview.md`](../architecture/framework-overview.md)               | Spec  | Active | Derived architecture reading surface; canonical truth remains in Tao, OpenSpec, ADR, DEC, package source, and package README surfaces. |
| DOC-ARCH-019 | [`architecture/implementation-reference.md`](../architecture/implementation-reference.md)   | Spec  | Active | Derived architecture reading surface; canonical truth remains in Tao, OpenSpec, ADR, DEC, package source, and package README surfaces. |
| DOC-ARCH-031 | [`architecture/lifecycle-and-diagnostics.md`](../architecture/lifecycle-and-diagnostics.md) | Spec  | Active | Derived architecture reading surface; canonical truth remains in Tao, OpenSpec, ADR, DEC, package source, and package README surfaces. |
| DOC-ARCH-036 | [`architecture/planning-boundary.md`](../architecture/planning-boundary.md)                 | Spec  | Active | Derived architecture reading surface; canonical truth remains in Tao, OpenSpec, ADR, DEC, package source, and package README surfaces. |
| DOC-ARCH-035 | [`architecture/type-system.md`](../architecture/type-system.md)                             | Spec  | Active | Derived architecture reading surface; canonical truth remains in Tao, OpenSpec, ADR, DEC, package source, and package README surfaces. |

### Architecture Decision Records

| Doc ID      | Path                                                                                                                                                                                              | Role      | Status     | Notes                                  |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------- | ---------- | -------------------------------------- |
| DOC-ADR-001 | [`adr/README.md`](../adr/README.md)                                                                                                                                                               | Index     | Active     |                                        |
| DOC-ADR-003 | [`adr/accepted/adr-001-immutability.md`](../adr/accepted/adr-001-immutability.md)                                                                                                                 | ADR       | Accepted   |                                        |
| DOC-ADR-002 | [`adr/accepted/adr-001-immutability/appendix.md`](../adr/accepted/adr-001-immutability/appendix.md)                                                                                               | Spec      | Active     |                                        |
| DOC-ADR-004 | [`adr/accepted/adr-002-effect-five-layer.md`](../adr/accepted/adr-002-effect-five-layer.md)                                                                                                       | ADR       | Accepted   |                                        |
| DOC-ADR-005 | [`adr/accepted/adr-003-effect-standardization.md`](../adr/accepted/adr-003-effect-standardization.md)                                                                                             | ADR       | Accepted   |                                        |
| DOC-ADR-006 | [`adr/accepted/adr-004-di-run-return.md`](../adr/accepted/adr-004-di-run-return.md)                                                                                                               | ADR       | Accepted   |                                        |
| DOC-ADR-007 | [`adr/accepted/adr-005-scope-abstraction.md`](../adr/accepted/adr-005-scope-abstraction.md)                                                                                                       | ADR       | Accepted   |                                        |
| DOC-ADR-008 | [`adr/accepted/adr-006-constructor-injection.md`](../adr/accepted/adr-006-constructor-injection.md)                                                                                               | ADR       | Accepted   |                                        |
| DOC-ADR-009 | [`adr/accepted/adr-007-exceptions-implementation.md`](../adr/accepted/adr-007-exceptions-implementation.md)                                                                                       | ADR       | Accepted   |                                        |
| DOC-ADR-010 | [`adr/accepted/adr-008-backports-integration.md`](../adr/accepted/adr-008-backports-integration.md)                                                                                               | ADR       | Accepted   |                                        |
| DOC-ADR-011 | [`adr/accepted/adr-009-type-variable-management.md`](../adr/accepted/adr-009-type-variable-management.md)                                                                                         | ADR       | Accepted   |                                        |
| DOC-ADR-012 | [`adr/accepted/adr-010-async-processing.md`](../adr/accepted/adr-010-async-processing.md)                                                                                                         | ADR       | Accepted   |                                        |
| DOC-ADR-013 | [`adr/accepted/adr-011-observability-strategy.md`](../adr/accepted/adr-011-observability-strategy.md)                                                                                             | ADR       | Accepted   |                                        |
| DOC-ADR-014 | [`adr/accepted/adr-012-thread-safety.md`](../adr/accepted/adr-012-thread-safety.md)                                                                                                               | ADR       | Accepted   |                                        |
| DOC-ADR-015 | [`adr/accepted/adr-013-progressive-compilation.md`](../adr/accepted/adr-013-progressive-compilation.md)                                                                                           | ADR       | Accepted   |                                        |
| DOC-ADR-016 | [`adr/accepted/adr-014-parallel-resolution.md`](../adr/accepted/adr-014-parallel-resolution.md)                                                                                                   | ADR       | Accepted   |                                        |
| DOC-ADR-017 | [`adr/accepted/adr-015-opentelemetry.md`](../adr/accepted/adr-015-opentelemetry.md)                                                                                                               | ADR       | Accepted   |                                        |
| DOC-ADR-018 | [`adr/accepted/adr-016-global-cache.md`](../adr/accepted/adr-016-global-cache.md)                                                                                                                 | ADR       | Accepted   |                                        |
| DOC-ADR-019 | [`adr/accepted/adr-017-hkt-simulation.md`](../adr/accepted/adr-017-hkt-simulation.md)                                                                                                             | ADR       | Accepted   |                                        |
| DOC-ADR-020 | [`adr/accepted/adr-018-graph-persistence.md`](../adr/accepted/adr-018-graph-persistence.md)                                                                                                       | ADR       | Accepted   |                                        |
| DOC-ADR-021 | [`adr/accepted/adr-020-enterprise-architecture.md`](../adr/accepted/adr-020-enterprise-architecture.md)                                                                                           | ADR       | Accepted   |                                        |
| DOC-ADR-022 | [`adr/accepted/adr-021-config-dsl-syntax-sugar.md`](../adr/accepted/adr-021-config-dsl-syntax-sugar.md)                                                                                           | ADR       | Accepted   |                                        |
| DOC-ADR-023 | [`adr/accepted/adr-022-operator-overloading.md`](../adr/accepted/adr-022-operator-overloading.md)                                                                                                 | ADR       | Accepted   |                                        |
| DOC-ADR-024 | [`adr/accepted/adr-023-result-type-definition.md`](../adr/accepted/adr-023-result-type-definition.md)                                                                                             | ADR       | Accepted   |                                        |
| DOC-ADR-025 | [`adr/accepted/adr-024-result-extensions.md`](../adr/accepted/adr-024-result-extensions.md)                                                                                                       | ADR       | Accepted   |                                        |
| DOC-ADR-026 | [`adr/accepted/adr-025-optional-dependencies.md`](../adr/accepted/adr-025-optional-dependencies.md)                                                                                               | ADR       | Accepted   |                                        |
| DOC-ADR-027 | [`adr/accepted/adr-026-serialization-strategy.md`](../adr/accepted/adr-026-serialization-strategy.md)                                                                                             | ADR       | Accepted   |                                        |
| DOC-ADR-028 | [`adr/accepted/adr-027-hook-contracts.md`](../adr/accepted/adr-027-hook-contracts.md)                                                                                                             | ADR       | Accepted   |                                        |
| DOC-ADR-029 | [`adr/accepted/adr-028-error-channel-policy.md`](../adr/accepted/adr-028-error-channel-policy.md)                                                                                                 | ADR       | Accepted   |                                        |
| DOC-ADR-031 | [`adr/accepted/adr-029-mapbackend-strategy.md`](../adr/accepted/adr-029-mapbackend-strategy.md)                                                                                                   | ADR       | Accepted   |                                        |
| DOC-ADR-030 | [`adr/accepted/adr-029-mapbackend-strategy/appendix.md`](../adr/accepted/adr-029-mapbackend-strategy/appendix.md)                                                                                 | Spec      | Active     |                                        |
| DOC-ADR-032 | [`adr/accepted/adr-030-dependency-key-policy.md`](../adr/accepted/adr-030-dependency-key-policy.md)                                                                                               | ADR       | Accepted   |                                        |
| DOC-ADR-033 | [`adr/accepted/adr-031-field-capability-absorption.md`](../adr/accepted/adr-031-field-capability-absorption.md)                                                                                   | ADR       | Accepted   |                                        |
| DOC-ADR-034 | [`adr/accepted/adr-032-python-portability-boundary.md`](../adr/accepted/adr-032-python-portability-boundary.md)                                                                                   | ADR       | Accepted   |                                        |
| DOC-ADR-035 | [`adr/accepted/adr-033-dependency-cycle-policy.md`](../adr/accepted/adr-033-dependency-cycle-policy.md)                                                                                           | ADR       | Accepted   |                                        |
| DOC-ADR-036 | [`adr/accepted/adr-034-pipeline-dsl-specification.md`](../adr/accepted/adr-034-pipeline-dsl-specification.md)                                                                                     | ADR       | Accepted   |                                        |
| DOC-ADR-037 | [`adr/accepted/adr-035-orchestration-adapter-contract.md`](../adr/accepted/adr-035-orchestration-adapter-contract.md)                                                                             | ADR       | Accepted   |                                        |
| DOC-ADR-038 | [`adr/accepted/adr-036-resource-limits-placement.md`](../adr/accepted/adr-036-resource-limits-placement.md)                                                                                       | ADR       | Accepted   |                                        |
| DOC-ADR-039 | [`adr/accepted/adr-037-ir-foundation-and-audit-envelope.md`](../adr/accepted/adr-037-ir-foundation-and-audit-envelope.md)                                                                         | ADR       | Accepted   |                                        |
| DOC-ADR-040 | [`adr/accepted/adr-038-repo-ontology-and-projection-control-plane.md`](../adr/accepted/adr-038-repo-ontology-and-projection-control-plane.md)                                                     | ADR       | Accepted   |                                        |
| DOC-ADR-041 | [`adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md`](../adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md) | ADR       | Accepted   |                                        |
| DOC-ADR-042 | [`adr/accepted/adr-040-package-topology-and-canonical-host-convergence.md`](../adr/accepted/adr-040-package-topology-and-canonical-host-convergence.md)                                           | ADR       | Accepted   |                                        |
| DOC-ADR-043 | [`adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md`](../adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md)                                                       | ADR       | Accepted   |                                        |
| DOC-ADR-044 | [`adr/adr-code-links.md`](../adr/adr-code-links.md)                                                                                                                                               | Reference | Active     | ADR/code bidirectional link registry   |
| DOC-ADR-045 | [`adr/adr-dependency-map.md`](../adr/adr-dependency-map.md)                                                                                                                                       | Reference | Active     |                                        |
| DOC-ADR-046 | [`adr/adr-index.md`](../adr/adr-index.md)                                                                                                                                                         | Index     | Active     |                                        |
| DOC-ADR-047 | [`adr/archive/adr-019-visualization.md`](../adr/archive/adr-019-visualization.md)                                                                                                                 | ADR       | Superseded | Archive path; historical surface only. |
| DOC-ADR-048 | [`adr/templates/adr-template.md`](../adr/templates/adr-template.md)                                                                                                                               | Template  | Draft      |                                        |

### Tool & Process Decisions

| Doc ID      | Path                                                                                                                                                                            | Role      | Status     | Notes                                             |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------- | ---------- | ------------------------------------------------- |
| DOC-DEC-001 | [`dec/README.md`](../dec/README.md)                                                                                                                                             | Index     | Active     | DEC index and navigation                          |
| DOC-DEC-002 | [`dec/accepted/dec-001-open-spec-governance.md`](../dec/accepted/dec-001-open-spec-governance.md)                                                                               | DEC       | Accepted   | DEC-001 OpenSpec governance                       |
| DOC-DEC-003 | [`dec/accepted/dec-003-architecture-tooling-likec4.md`](../dec/accepted/dec-003-architecture-tooling-likec4.md)                                                                 | DEC       | Accepted   | DEC-003 LikeC4 tooling decision                   |
| DOC-DEC-004 | [`dec/accepted/dec-004-architecture-checks-python.md`](../dec/accepted/dec-004-architecture-checks-python.md)                                                                   | DEC       | Accepted   | DEC-004 Python checks decision                    |
| DOC-DEC-005 | [`dec/accepted/dec-008-openspec-only-sdd-toolchain.md`](../dec/accepted/dec-008-openspec-only-sdd-toolchain.md)                                                                 | DEC       | Accepted   | DEC-008 OpenSpec-only SDD toolchain               |
| DOC-DEC-006 | [`dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md`](../dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md)       | DEC       | Accepted   |                                                   |
| DOC-DEC-007 | [`dec/accepted/dec-010-whole-repo-structural-compression-and-reuse-first-execution.md`](../dec/accepted/dec-010-whole-repo-structural-compression-and-reuse-first-execution.md) | DEC       | Accepted   |                                                   |
| DOC-DEC-008 | [`dec/accepted/dec-011-single-command-plane-and-directive-driven-convergence.md`](../dec/accepted/dec-011-single-command-plane-and-directive-driven-convergence.md)             | DEC       | Accepted   |                                                   |
| DOC-DEC-009 | [`dec/archive/dec-002-architecture-tooling-structurizr.md`](../dec/archive/dec-002-architecture-tooling-structurizr.md)                                                         | DEC       | Superseded | DEC-002 Structurizr tooling decision              |
| DOC-DEC-010 | [`dec/archive/dec-005-superseded-sdd-tooling-selection.md`](../dec/archive/dec-005-superseded-sdd-tooling-selection.md)                                                         | DEC       | Superseded | Archive path; historical surface only.            |
| DOC-DEC-011 | [`dec/archive/dec-006-enterprise-agentic-control-plane.md`](../dec/archive/dec-006-enterprise-agentic-control-plane.md)                                                         | DEC       | Superseded | DEC-006 enterprise control plane                  |
| DOC-DEC-012 | [`dec/archive/dec-007-provider-boundary-and-single-master-enforcement.md`](../dec/archive/dec-007-provider-boundary-and-single-master-enforcement.md)                           | DEC       | Superseded | DEC-007 provider boundary enforcement             |
| DOC-DEC-013 | [`dec/dec-code-links.md`](../dec/dec-code-links.md)                                                                                                                             | Reference | Active     | DEC-to-implementation bidirectional link registry |
| DOC-DEC-014 | [`dec/dec-dependency-map.md`](../dec/dec-dependency-map.md)                                                                                                                     | Reference | Active     | DEC-to-DEC reference map                          |
| DOC-DEC-015 | [`dec/dec-index.md`](../dec/dec-index.md)                                                                                                                                       | Index     | Active     |                                                   |
| DOC-DEC-016 | [`dec/templates/dec-template.md`](../dec/templates/dec-template.md)                                                                                                             | Template  | Draft      | Template for new tooling and process decisions    |

### Guides

| Doc ID        | Path                                                                                                                                                  | Role  | Status     | Notes                                                                  |
| ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | ----- | ---------- | ---------------------------------------------------------------------- |
| DOC-GUIDE-001 | [`guides/README.md`](../guides/README.md)                                                                                                             | Index | Active     |                                                                        |
| DOC-GUIDE-002 | [`guides/design/design-style-guide.md`](../guides/design/design-style-guide.md)                                                                       | Spec  | Active     |                                                                        |
| DOC-GUIDE-003 | [`guides/fp/README.md`](../guides/fp/README.md)                                                                                                       | Index | Active     |                                                                        |
| DOC-GUIDE-004 | [`guides/perf/README.md`](../guides/perf/README.md)                                                                                                   | Index | Active     |                                                                        |
| DOC-GUIDE-005 | [`guides/perf/benchmarks.md`](../guides/perf/benchmarks.md)                                                                                           | Spec  | Active     |                                                                        |
| DOC-GUIDE-006 | [`guides/perf/resource-limits-tuning.md`](../guides/perf/resource-limits-tuning.md)                                                                   | Spec  | Active     |                                                                        |
| DOC-GUIDE-007 | [`guides/perf/troubleshooting.md`](../guides/perf/troubleshooting.md)                                                                                 | Spec  | Active     |                                                                        |
| DOC-GUIDE-008 | [`guides/reference/README.md`](../guides/reference/README.md)                                                                                         | Index | Active     |                                                                        |
| DOC-GUIDE-009 | [`guides/reference/archive/control-plane-unified-operating-baseline.md`](../guides/reference/archive/control-plane-unified-operating-baseline.md)     | Spec  | Superseded | Archive path; historical surface only.                                 |
| DOC-GUIDE-010 | [`guides/reference/autonomous-execution.md`](../guides/reference/autonomous-execution.md)                                                             | Spec  | Active     |                                                                        |
| DOC-GUIDE-011 | [`guides/reference/cli-config-precedence.md`](../guides/reference/cli-config-precedence.md)                                                           | Guide | Active     |                                                                        |
| DOC-GUIDE-012 | [`guides/reference/decision-record-operating-model.md`](../guides/reference/decision-record-operating-model.md)                                       | Guide | Active     |                                                                        |
| DOC-GUIDE-013 | [`guides/reference/developer-cheatsheet.md`](../guides/reference/developer-cheatsheet.md)                                                             | Guide | Active     |                                                                        |
| DOC-GUIDE-014 | [`guides/reference/docker-first-runtime-governance-roadmap.md`](../guides/reference/docker-first-runtime-governance-roadmap.md)                       | Guide | Active     |                                                                        |
| DOC-GUIDE-015 | [`guides/reference/documentation-operating-model.md`](../guides/reference/documentation-operating-model.md)                                           | Guide | Active     |                                                                        |
| DOC-GUIDE-016 | [`guides/reference/documentation-style-guide.md`](../guides/reference/documentation-style-guide.md)                                                   | Guide | Active     |                                                                        |
| DOC-GUIDE-017 | [`guides/reference/documentation-system-adoption.md`](../guides/reference/documentation-system-adoption.md)                                           | Guide | Active     |                                                                        |
| DOC-GUIDE-040 | [`guides/reference/experiment-lane-runbook.md`](../guides/reference/experiment-lane-runbook.md)                                                       | Guide | Active     |                                                                        |
| DOC-GUIDE-018 | [`guides/reference/format-selection-guide.md`](../guides/reference/format-selection-guide.md)                                                         | Guide | Active     |                                                                        |
| DOC-GUIDE-019 | [`guides/reference/glossary.md`](../guides/reference/glossary.md)                                                                                     | Guide | Active     |                                                                        |
| DOC-GUIDE-020 | [`guides/reference/ide-tooling.md`](../guides/reference/ide-tooling.md)                                                                               | Guide | Active     |                                                                        |
| DOC-GUIDE-041 | [`guides/reference/modern-tooling-replacement-matrix.md`](../guides/reference/modern-tooling-replacement-matrix.md)                                   | Spec  | Active     | Reference authority for host environment tooling replacement judgment. |
| DOC-GUIDE-039 | [`guides/reference/openspec-profile-repair.md`](../guides/reference/openspec-profile-repair.md)                                                       | Guide | Active     |                                                                        |
| DOC-GUIDE-021 | [`guides/reference/package-metadata-policy.md`](../guides/reference/package-metadata-policy.md)                                                       | Guide | Active     |                                                                        |
| DOC-GUIDE-022 | [`guides/reference/quick-reference.md`](../guides/reference/quick-reference.md)                                                                       | Guide | Active     |                                                                        |
| DOC-GUIDE-023 | [`guides/reference/repo-governance-executive-brief.md`](../guides/reference/repo-governance-executive-brief.md)                                       | Guide | Active     |                                                                        |
| DOC-GUIDE-024 | [`guides/reference/repo-governance-operating-model.md`](../guides/reference/repo-governance-operating-model.md)                                       | Guide | Active     |                                                                        |
| DOC-GUIDE-025 | [`guides/reference/repo-layout.md`](../guides/reference/repo-layout.md)                                                                               | Spec  | Active     |                                                                        |
| DOC-GUIDE-026 | [`guides/reference/runbook-registry-governance-rollout-closure.md`](../guides/reference/runbook-registry-governance-rollout-closure.md)               | Guide | Active     |                                                                        |
| DOC-GUIDE-027 | [`guides/reference/runbook-registry-justfile-and-ci.md`](../guides/reference/runbook-registry-justfile-and-ci.md)                                     | Guide | Archived   |                                                                        |
| DOC-GUIDE-028 | [`guides/reference/runbook-registry.md`](../guides/reference/runbook-registry.md)                                                                     | Spec  | Active     |                                                                        |
| DOC-GUIDE-029 | [`guides/reference/spec-workflow.md`](../guides/reference/spec-workflow.md)                                                                           | Spec  | Active     |                                                                        |
| DOC-GUIDE-030 | [`guides/reference/temporal-migration-playbook.md`](../guides/reference/temporal-migration-playbook.md)                                               | Spec  | Active     |                                                                        |
| DOC-GUIDE-031 | [`guides/reference/testing-strategy.md`](../guides/reference/testing-strategy.md)                                                                     | Spec  | Active     |                                                                        |
| DOC-GUIDE-032 | [`guides/usage/README.md`](../guides/usage/README.md)                                                                                                 | Index | Active     |                                                                        |
| DOC-GUIDE-034 | [`guides/usage/application-patterns.md`](../guides/usage/application-patterns.md)                                                                     | Spec  | Active     |                                                                        |
| DOC-GUIDE-033 | [`guides/usage/application-patterns/system-spec-and-pipeline-patterns.md`](../guides/usage/application-patterns/system-spec-and-pipeline-patterns.md) | Spec  | Active     |                                                                        |
| DOC-GUIDE-035 | [`guides/usage/code-examples.md`](../guides/usage/code-examples.md)                                                                                   | Spec  | Active     |                                                                        |
| DOC-GUIDE-036 | [`guides/usage/enterprise-positioning.md`](../guides/usage/enterprise-positioning.md)                                                                 | Spec  | Active     |                                                                        |
| DOC-GUIDE-038 | [`guides/usage/migration-guide.md`](../guides/usage/migration-guide.md)                                                                               | Spec  | Active     |                                                                        |
| DOC-GUIDE-037 | [`guides/usage/migration-guide/best-practices-and-troubleshooting.md`](../guides/usage/migration-guide/best-practices-and-troubleshooting.md)         | Spec  | Active     |                                                                        |

### Data Platform Guides

| Doc ID       | Path                                                                                                                              | Role  | Status | Notes |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------- | ----- | ------ | ----- |
| DOC-DATA-001 | [`guides/data-platform/README.md`](../guides/data-platform/README.md)                                                             | Index | Active |       |
| DOC-DATA-002 | [`guides/data-platform/adapters.md`](../guides/data-platform/adapters.md)                                                         | Spec  | Active |       |
| DOC-DATA-003 | [`guides/data-platform/appendix.md`](../guides/data-platform/appendix.md)                                                         | Spec  | Active |       |
| DOC-DATA-007 | [`guides/data-platform/connectors.md`](../guides/data-platform/connectors.md)                                                     | Spec  | Active |       |
| DOC-DATA-004 | [`guides/data-platform/connectors/quant-daily-e2e.md`](../guides/data-platform/connectors/quant-daily-e2e.md)                     | Spec  | Active |       |
| DOC-DATA-005 | [`guides/data-platform/connectors/rdbms-to-dolphindb.md`](../guides/data-platform/connectors/rdbms-to-dolphindb.md)               | Spec  | Active |       |
| DOC-DATA-006 | [`guides/data-platform/connectors/sql-and-dolphindb.md`](../guides/data-platform/connectors/sql-and-dolphindb.md)                 | Spec  | Active |       |
| DOC-DATA-008 | [`guides/data-platform/data-platform-overview.md`](../guides/data-platform/data-platform-overview.md)                             | Spec  | Active |       |
| DOC-DATA-009 | [`guides/data-platform/dsl.md`](../guides/data-platform/dsl.md)                                                                   | Spec  | Active |       |
| DOC-DATA-010 | [`guides/data-platform/ecosystem-integration-mechanisms.md`](../guides/data-platform/ecosystem-integration-mechanisms.md)         | Guide | Active |       |
| DOC-DATA-011 | [`guides/data-platform/governance-observability.md`](../guides/data-platform/governance-observability.md)                         | Spec  | Active |       |
| DOC-DATA-012 | [`guides/data-platform/ir-execution-architecture.md`](../guides/data-platform/ir-execution-architecture.md)                       | Spec  | Active |       |
| DOC-DATA-016 | [`guides/data-platform/operations.md`](../guides/data-platform/operations.md)                                                     | Spec  | Active |       |
| DOC-DATA-013 | [`guides/data-platform/operations/governance-and-compliance.md`](../guides/data-platform/operations/governance-and-compliance.md) | Spec  | Active |       |
| DOC-DATA-014 | [`guides/data-platform/operations/hot-path-sla-5s.md`](../guides/data-platform/operations/hot-path-sla-5s.md)                     | Spec  | Active |       |
| DOC-DATA-015 | [`guides/data-platform/operations/incident-template.md`](../guides/data-platform/operations/incident-template.md)                 | Spec  | Active |       |
| DOC-DATA-017 | [`guides/data-platform/pit-cdc/foundations.md`](../guides/data-platform/pit-cdc/foundations.md)                                   | Spec  | Active |       |
| DOC-DATA-018 | [`guides/data-platform/quant-platform-blueprint.md`](../guides/data-platform/quant-platform-blueprint.md)                         | Spec  | Active |       |
| DOC-DATA-019 | [`guides/data-platform/spec-plan-runner.md`](../guides/data-platform/spec-plan-runner.md)                                         | Spec  | Active |       |

### Planning

| Doc ID       | Path                                                                                                                                                                          | Role     | Status   | Notes                                                                                    |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | -------- | ---------------------------------------------------------------------------------------- |
| DOC-PLAN-001 | [`planning/README.md`](../planning/README.md)                                                                                                                                 | Index    | Active   |                                                                                          |
| DOC-PLAN-019 | [`planning/archive/authority-lock-gitlab-single-master-plan.md`](../planning/archive/authority-lock-gitlab-single-master-plan.md)                                             | Spec     | Archived | Archive path; historical surface only.                                                   |
| DOC-PLAN-015 | [`planning/archive/co-000-enterprise-cutover-planning-index.md`](../planning/archive/co-000-enterprise-cutover-planning-index.md)                                             | Index    | Archived | Archived transition index; current execution authority lives in operations and OpenSpec. |
| DOC-PLAN-002 | [`planning/archive/co-001-enterprise-agentic-platform-cutover-playbook.md`](../planning/archive/co-001-enterprise-agentic-platform-cutover-playbook.md)                       | Spec     | Archived | Archive path; historical surface only.                                                   |
| DOC-PLAN-003 | [`planning/archive/co-004-toolchain-integration-and-replacement-matrix.md`](../planning/archive/co-004-toolchain-integration-and-replacement-matrix.md)                       | Spec     | Archived | Archive path; historical surface only.                                                   |
| DOC-PLAN-004 | [`planning/archive/co-005-unattended-execution-full-roadmap.md`](../planning/archive/co-005-unattended-execution-full-roadmap.md)                                             | Spec     | Archived | Archive path; historical surface only.                                                   |
| DOC-PLAN-005 | [`planning/archive/co-006-agentic-toolchain-runtime-stack.md`](../planning/archive/co-006-agentic-toolchain-runtime-stack.md)                                                 | Spec     | Archived | Archive path; historical surface only.                                                   |
| DOC-PLAN-006 | [`planning/archive/co-007-provider-readiness-boundary-productionization-plan.md`](../planning/archive/co-007-provider-readiness-boundary-productionization-plan.md)           | Spec     | Archived | Archive path; historical surface only.                                                   |
| DOC-PLAN-007 | [`planning/archive/co-008-provider-authority-acceptance-gate-catalog.md`](../planning/archive/co-008-provider-authority-acceptance-gate-catalog.md)                           | Spec     | Archived | Archive path; historical surface only.                                                   |
| DOC-PLAN-008 | [`planning/archive/co-009-cutover-stage-orchestration-protocol.md`](../planning/archive/co-009-cutover-stage-orchestration-protocol.md)                                       | Spec     | Archived | Archive path; historical surface only.                                                   |
| DOC-PLAN-009 | [`planning/archive/co-010-openspec-inventory-and-cutover-matrix.md`](../planning/archive/co-010-openspec-inventory-and-cutover-matrix.md)                                     | Spec     | Archived | Archive path; historical surface only.                                                   |
| DOC-PLAN-010 | [`planning/archive/eco-001-ecosystem-plan.md`](../planning/archive/eco-001-ecosystem-plan.md)                                                                                 | Spec     | Archived | Archive path; historical surface only.                                                   |
| DOC-PLAN-011 | [`planning/archive/eco-002-ssot-alignment-checklist.md`](../planning/archive/eco-002-ssot-alignment-checklist.md)                                                             | Spec     | Archived | Archive path; historical surface only.                                                   |
| DOC-PLAN-012 | [`planning/archive/eco-003-closed-loop-checklist.md`](../planning/archive/eco-003-closed-loop-checklist.md)                                                                   | Spec     | Archived | Archive path; historical surface only.                                                   |
| DOC-PLAN-013 | [`planning/archive/eco-004-architecture-map-and-progress-ledger.md`](../planning/archive/eco-004-architecture-map-and-progress-ledger.md)                                     | Spec     | Archived | Archive path; historical surface only.                                                   |
| DOC-PLAN-023 | [`planning/archive/eco-005-ecosystem-plan-appendix.md`](../planning/archive/eco-005-ecosystem-plan-appendix.md)                                                               | Appendix | Archived | Historical appendix retained for archived ecosystem plan.                                |
| DOC-PLAN-025 | [`planning/archive/ecosystem-plan/core-architecture-overview.md`](../planning/archive/ecosystem-plan/core-architecture-overview.md)                                           | Spec     | Archived | Historical planning split retained for archived ecosystem plan.                          |
| DOC-PLAN-026 | [`planning/archive/ecosystem-plan/core-dependency-policy.md`](../planning/archive/ecosystem-plan/core-dependency-policy.md)                                                   | Spec     | Archived | Historical planning split retained for archived ecosystem plan.                          |
| DOC-PLAN-027 | [`planning/archive/ecosystem-plan/core-scope-di-effect-core.md`](../planning/archive/ecosystem-plan/core-scope-di-effect-core.md)                                             | Spec     | Archived | Historical planning split retained for archived ecosystem plan.                          |
| DOC-PLAN-028 | [`planning/archive/ecosystem-plan/design-ssot-alignment.md`](../planning/archive/ecosystem-plan/design-ssot-alignment.md)                                                     | Spec     | Archived | Historical planning split retained for archived ecosystem plan.                          |
| DOC-PLAN-029 | [`planning/archive/ecosystem-plan/eco-010-observability-package-detail.md`](../planning/archive/ecosystem-plan/eco-010-observability-package-detail.md)                       | Planning | Archived | Historical planning split retained for archived ecosystem plan.                          |
| DOC-PLAN-030 | [`planning/archive/ecosystem-plan/eco-011-testing-package-detail.md`](../planning/archive/ecosystem-plan/eco-011-testing-package-detail.md)                                   | Planning | Archived | Historical planning split retained for archived ecosystem plan.                          |
| DOC-PLAN-031 | [`planning/archive/ecosystem-plan/eco-012-functional-and-data-package-detail.md`](../planning/archive/ecosystem-plan/eco-012-functional-and-data-package-detail.md)           | Planning | Archived | Historical planning split retained for archived ecosystem plan.                          |
| DOC-PLAN-032 | [`planning/archive/ecosystem-plan/eco-013-monorepo-layout.md`](../planning/archive/ecosystem-plan/eco-013-monorepo-layout.md)                                                 | Planning | Archived | Historical planning split retained for archived ecosystem plan.                          |
| DOC-PLAN-033 | [`planning/archive/ecosystem-plan/eco-014-versioning-and-release.md`](../planning/archive/ecosystem-plan/eco-014-versioning-and-release.md)                                   | Planning | Archived | Historical planning split retained for archived ecosystem plan.                          |
| DOC-PLAN-034 | [`planning/archive/ecosystem-plan/eco-015-migration-guidance.md`](../planning/archive/ecosystem-plan/eco-015-migration-guidance.md)                                           | Planning | Archived | Historical planning split retained for archived ecosystem plan.                          |
| DOC-PLAN-035 | [`planning/archive/ecosystem-plan/eco-016-risk-register.md`](../planning/archive/ecosystem-plan/eco-016-risk-register.md)                                                     | Planning | Archived | Historical planning split retained for archived ecosystem plan.                          |
| DOC-PLAN-036 | [`planning/archive/ecosystem-plan/eco-017-expert-committee-review-summary.md`](../planning/archive/ecosystem-plan/eco-017-expert-committee-review-summary.md)                 | Planning | Archived | Historical planning split retained for archived ecosystem plan.                          |
| DOC-PLAN-037 | [`planning/archive/ecosystem-plan/eco-018-multi-agent-coordination-roadmap.md`](../planning/archive/ecosystem-plan/eco-018-multi-agent-coordination-roadmap.md)               | Planning | Archived | Historical planning split retained for archived ecosystem plan.                          |
| DOC-PLAN-038 | [`planning/archive/ecosystem-plan/eco-019-open-decisions.md`](../planning/archive/ecosystem-plan/eco-019-open-decisions.md)                                                   | Planning | Archived | Historical planning split retained for archived ecosystem plan.                          |
| DOC-PLAN-039 | [`planning/archive/ecosystem-plan/eco-020-next-actions.md`](../planning/archive/ecosystem-plan/eco-020-next-actions.md)                                                       | Planning | Archived | Historical planning split retained for archived ecosystem plan.                          |
| DOC-PLAN-040 | [`planning/archive/ecosystem-plan/eco-021-execution-roadmap-stages-0-5.md`](../planning/archive/ecosystem-plan/eco-021-execution-roadmap-stages-0-5.md)                       | Planning | Archived | Historical planning split retained for archived ecosystem plan.                          |
| DOC-PLAN-041 | [`planning/archive/ecosystem-plan/executive-summary.md`](../planning/archive/ecosystem-plan/executive-summary.md)                                                             | Spec     | Archived | Historical planning split retained for archived ecosystem plan.                          |
| DOC-PLAN-042 | [`planning/archive/ecosystem-plan/extension-panorama-full-ecosystem.md`](../planning/archive/ecosystem-plan/extension-panorama-full-ecosystem.md)                             | Spec     | Archived | Historical planning split retained for archived ecosystem plan.                          |
| DOC-PLAN-043 | [`planning/archive/ecosystem-plan/goals.md`](../planning/archive/ecosystem-plan/goals.md)                                                                                     | Spec     | Archived | Historical planning split retained for archived ecosystem plan.                          |
| DOC-PLAN-044 | [`planning/archive/ecosystem-plan/non-goals.md`](../planning/archive/ecosystem-plan/non-goals.md)                                                                             | Spec     | Archived | Historical planning split retained for archived ecosystem plan.                          |
| DOC-PLAN-045 | [`planning/archive/ecosystem-plan/stdlib-scope-di-effect-stdlib.md`](../planning/archive/ecosystem-plan/stdlib-scope-di-effect-stdlib.md)                                     | Spec     | Archived | Historical planning split retained for archived ecosystem plan.                          |
| DOC-PLAN-020 | [`planning/archive/enterprise-agentic-full-picture-blueprint.md`](../planning/archive/enterprise-agentic-full-picture-blueprint.md)                                           | Spec     | Archived | Archive path; historical surface only.                                                   |
| DOC-PLAN-021 | [`planning/archive/enterprise-agentic-master-execution-plan.md`](../planning/archive/enterprise-agentic-master-execution-plan.md)                                             | Spec     | Archived | Archive path; historical surface only.                                                   |
| DOC-PLAN-022 | [`planning/archive/information-architecture-canonicalization-plan.md`](../planning/archive/information-architecture-canonicalization-plan.md)                                 | Spec     | Archived | Archive path; historical surface only.                                                   |
| DOC-PLAN-014 | [`planning/archive/ir-001-execution-plan.md`](../planning/archive/ir-001-execution-plan.md)                                                                                   | Spec     | Archived | Archive path; historical surface only.                                                   |
| DOC-PLAN-046 | [`planning/archive/ir-execution-plan/cross-agent-coordination.md`](../planning/archive/ir-execution-plan/cross-agent-coordination.md)                                         | Spec     | Archived | Historical planning split retained for archived IR execution plan.                       |
| DOC-PLAN-047 | [`planning/archive/ir-execution-plan/data-platform-scenario-mapping.md`](../planning/archive/ir-execution-plan/data-platform-scenario-mapping.md)                             | Spec     | Archived | Historical planning split retained for archived IR execution plan.                       |
| DOC-PLAN-048 | [`planning/archive/ir-execution-plan/effort-risk-decisions-and-references.md`](../planning/archive/ir-execution-plan/effort-risk-decisions-and-references.md)                 | Spec     | Archived | Historical planning split retained for archived IR execution plan.                       |
| DOC-PLAN-049 | [`planning/archive/ir-execution-plan/executive-summary-and-goals.md`](../planning/archive/ir-execution-plan/executive-summary-and-goals.md)                                   | Spec     | Archived | Historical planning split retained for archived IR execution plan.                       |
| DOC-PLAN-050 | [`planning/archive/ir-execution-plan/stage-0-1-implementation-tasks-and-footprint.md`](../planning/archive/ir-execution-plan/stage-0-1-implementation-tasks-and-footprint.md) | Spec     | Archived | Historical planning split retained for archived IR execution plan.                       |
| DOC-PLAN-051 | [`planning/archive/ir-execution-plan/stage-2-6-detailed-plan.md`](../planning/archive/ir-execution-plan/stage-2-6-detailed-plan.md)                                           | Spec     | Archived | Historical planning split retained for archived IR execution plan.                       |
| DOC-PLAN-052 | [`planning/archive/ir-execution-plan/stage-2-6-execution-breakdown.md`](../planning/archive/ir-execution-plan/stage-2-6-execution-breakdown.md)                               | Spec     | Archived | Historical planning split retained for archived IR execution plan.                       |
| DOC-PLAN-053 | [`planning/archive/ir-execution-plan/stage-plan-month-1.md`](../planning/archive/ir-execution-plan/stage-plan-month-1.md)                                                     | Spec     | Archived | Historical planning split retained for archived IR execution plan.                       |
| DOC-PLAN-054 | [`planning/archive/next-steps-roadmap-appendix.md`](../planning/archive/next-steps-roadmap-appendix.md)                                                                       | Spec     | Archived | Historical documentation roadmap appendix retained for planning traceability.            |
| DOC-PLAN-055 | [`planning/archive/next-steps-roadmap.md`](../planning/archive/next-steps-roadmap.md)                                                                                         | Spec     | Archived | Historical documentation roadmap retained for planning traceability.                     |

### Operations

| Doc ID      | Path                                                                                                                                                                                  | Role      | Status   | Notes                                                                                |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------- | -------- | ------------------------------------------------------------------------------------ |
| DOC-OPS-001 | [`operations/agentic-workspace.md`](../operations/agentic-workspace.md)                                                                                                               | Spec      | Active   |                                                                                      |
| DOC-OPS-002 | [`operations/blueprint/README.md`](../operations/blueprint/README.md)                                                                                                                 | Index     | Active   |                                                                                      |
| DOC-OPS-003 | [`operations/blueprint/bp-001-repository-mechanism-landscape.md`](../operations/blueprint/bp-001-repository-mechanism-landscape.md)                                                   | Spec      | Active   |                                                                                      |
| DOC-OPS-004 | [`operations/blueprint/bp-002-local-first-pluggable-architecture.md`](../operations/blueprint/bp-002-local-first-pluggable-architecture.md)                                           | Spec      | Active   |                                                                                      |
| DOC-OPS-005 | [`operations/blueprint/bp-003-docos-design.md`](../operations/blueprint/bp-003-docos-design.md)                                                                                       | Spec      | Active   |                                                                                      |
| DOC-OPS-006 | [`operations/blueprint/bp-004-implementation-program-and-residue-erasure.md`](../operations/blueprint/bp-004-implementation-program-and-residue-erasure.md)                           | Spec      | Active   |                                                                                      |
| DOC-OPS-007 | [`operations/blueprint/bp-005-ide-adapter-strategy-pycharm-vscode.md`](../operations/blueprint/bp-005-ide-adapter-strategy-pycharm-vscode.md)                                         | Spec      | Active   |                                                                                      |
| DOC-OPS-008 | [`operations/blueprint/bp-006-tool-capability-contract-openspec.md`](../operations/blueprint/bp-006-tool-capability-contract-openspec.md)                                             | Spec      | Active   |                                                                                      |
| DOC-OPS-009 | [`operations/blueprint/bp-007-w0-baseline-freeze-conflict-matrix.md`](../operations/blueprint/bp-007-w0-baseline-freeze-conflict-matrix.md)                                           | Spec      | Archived | Historical evidence only; frozen baseline conflict matrix.                           |
| DOC-OPS-010 | [`operations/blueprint/bp-008-execution-wave-status-and-next-batch.md`](../operations/blueprint/bp-008-execution-wave-status-and-next-batch.md)                                       | Spec      | Active   |                                                                                      |
| DOC-OPS-011 | [`operations/blueprint/bp-009-stability-window-and-doc-governance-playbook.md`](../operations/blueprint/bp-009-stability-window-and-doc-governance-playbook.md)                       | Spec      | Archived | Historical evidence only; superseded by problem-triggered execution surfaces.        |
| DOC-OPS-012 | [`operations/blueprint/bp-010-p4-master-switch-live-verification.md`](../operations/blueprint/bp-010-p4-master-switch-live-verification.md)                                           | Spec      | Archived | Historical evidence only; records obsolete pre-control-plane master-switch drill.    |
| DOC-OPS-013 | [`operations/blueprint/bp-011-p4-master-switch-snapshot-runbook.md`](../operations/blueprint/bp-011-p4-master-switch-snapshot-runbook.md)                                             | Spec      | Archived | Historical evidence only; records obsolete pre-control-plane master-switch snapshot. |
| DOC-OPS-014 | [`operations/blueprint/bp-012-p4-ops-cycle-live-verification.md`](../operations/blueprint/bp-012-p4-ops-cycle-live-verification.md)                                                   | Spec      | Archived | Historical evidence only; records obsolete live ops-cycle verification.              |
| DOC-OPS-015 | [`operations/blueprint/bp-013-active-scope-guard-and-provider-contract-decoupling.md`](../operations/blueprint/bp-013-active-scope-guard-and-provider-contract-decoupling.md)         | Spec      | Archived | Historical evidence only; retained for provider-decoupling traceability.             |
| DOC-OPS-016 | [`operations/blueprint/bp-014-p6-residue-theme-pruning-roadmap.md`](../operations/blueprint/bp-014-p6-residue-theme-pruning-roadmap.md)                                               | Spec      | Archived | Historical evidence only; planning/02 pruning roadmap sealed.                        |
| DOC-OPS-017 | [`operations/blueprint/bp-015-p6-residue-archive-candidate-queue.md`](../operations/blueprint/bp-015-p6-residue-archive-candidate-queue.md)                                           | Spec      | Archived | Historical evidence only; archive candidate execution queue sealed.                  |
| DOC-OPS-018 | [`operations/blueprint/bp-016-acceptance-closeout-and-baseline-freeze.md`](../operations/blueprint/bp-016-acceptance-closeout-and-baseline-freeze.md)                                 | Spec      | Active   |                                                                                      |
| DOC-OPS-019 | [`operations/blueprint/bp-017-run-mode-operations-and-slo.md`](../operations/blueprint/bp-017-run-mode-operations-and-slo.md)                                                         | Spec      | Archived | Historical evidence only; superseded by newer trigger-entry authority surfaces.      |
| DOC-OPS-020 | [`operations/blueprint/bp-018-weekly-run-mode-report-template.md`](../operations/blueprint/bp-018-weekly-run-mode-report-template.md)                                                 | Spec      | Archived | Historical sealed template; superseded by bp-017 and bp-021.                         |
| DOC-OPS-021 | [`operations/blueprint/bp-019-monthly-full-chain-rehearsal-2026-03.md`](../operations/blueprint/bp-019-monthly-full-chain-rehearsal-2026-03.md)                                       | Spec      | Archived | Historical evidence only; monthly rehearsal sealed.                                  |
| DOC-OPS-022 | [`operations/blueprint/bp-020-blueprint-authority-and-historical-entry-map.md`](../operations/blueprint/bp-020-blueprint-authority-and-historical-entry-map.md)                       | Spec      | Active   |                                                                                      |
| DOC-OPS-023 | [`operations/blueprint/bp-021-problem-triggered-execution-and-handoff-hardening-plan.md`](../operations/blueprint/bp-021-problem-triggered-execution-and-handoff-hardening-plan.md)   | Spec      | Active   |                                                                                      |
| DOC-OPS-024 | [`operations/blueprint/bp-022-repo-ontology-and-repoos-control-plane.md`](../operations/blueprint/bp-022-repo-ontology-and-repoos-control-plane.md)                                   | Spec      | Active   |                                                                                      |
| DOC-OPS-025 | [`operations/blueprint/bp-023-subject-transition-kernel-blueprint.md`](../operations/blueprint/bp-023-subject-transition-kernel-blueprint.md)                                         | Spec      | Active   |                                                                                      |
| DOC-OPS-026 | [`operations/blueprint/bp-024-full-mechanism-coverage-and-convergence-map.md`](../operations/blueprint/bp-024-full-mechanism-coverage-and-convergence-map.md)                         | Spec      | Active   |                                                                                      |
| DOC-OPS-027 | [`operations/blueprint/bp-025-kernel-convergence-and-residue-erasure.md`](../operations/blueprint/bp-025-kernel-convergence-and-residue-erasure.md)                                   | Spec      | Active   |                                                                                      |
| DOC-OPS-028 | [`operations/blueprint/bp-026-tao-system-full-landing-plan.md`](../operations/blueprint/bp-026-tao-system-full-landing-plan.md)                                                       | Spec      | Active   |                                                                                      |
| DOC-OPS-044 | [`operations/blueprint/bp-027-dual-rail-transition-runtime-closure.md`](../operations/blueprint/bp-027-dual-rail-transition-runtime-closure.md)                                       | Reference | Active   |                                                                                      |
| DOC-OPS-029 | [`operations/blueprint/bp-032-convergence-velocity-and-close-first-execution-protocol.md`](../operations/blueprint/bp-032-convergence-velocity-and-close-first-execution-protocol.md) | Spec      | Active   |                                                                                      |
| DOC-OPS-046 | [`operations/blueprint/bp-033-dual-rail-architecture-and-roadmap.md`](../operations/blueprint/bp-033-dual-rail-architecture-and-roadmap.md)                                           | Reference | Active   |                                                                                      |
| DOC-OPS-047 | [`operations/blueprint/bp-034-dual-rail-perfect-terminal-architecture.md`](../operations/blueprint/bp-034-dual-rail-perfect-terminal-architecture.md)                                 | Reference | Active   |                                                                                      |
| DOC-OPS-048 | [`operations/blueprint/bp-035-terminal-architecture-canonical-blueprint.md`](../operations/blueprint/bp-035-terminal-architecture-canonical-blueprint.md)                             | Reference | Active   |                                                                                      |
| DOC-OPS-049 | [`operations/blueprint/bp-036-event-bus-runtime-substrate-adoption.md`](../operations/blueprint/bp-036-event-bus-runtime-substrate-adoption.md)                                       | Reference | Active   |                                                                                      |
| DOC-OPS-050 | [`operations/blueprint/bp-037-framework-dependency-retirement-selection.md`](../operations/blueprint/bp-037-framework-dependency-retirement-selection.md)                             | Reference | Active   |                                                                                      |
| DOC-OPS-051 | [`operations/blueprint/bp-038-data-quant-hotpath-architecture.md`](../operations/blueprint/bp-038-data-quant-hotpath-architecture.md)                                                 | Reference | Active   |                                                                                      |
| DOC-OPS-052 | [`operations/blueprint/bp-039-package-topology-core-convergence.md`](../operations/blueprint/bp-039-package-topology-core-convergence.md)                                             | Reference | Active   |                                                                                      |
| DOC-OPS-056 | [`operations/blueprint/bp-040-final-validation-worktree-closeout.md`](../operations/blueprint/bp-040-final-validation-worktree-closeout.md)                                           | Reference | Active   |                                                                                      |
| DOC-OPS-030 | [`operations/ci-checklist.md`](../operations/ci-checklist.md)                                                                                                                         | Spec      | Active   |                                                                                      |
| DOC-OPS-031 | [`operations/ci-contract.md`](../operations/ci-contract.md)                                                                                                                           | Spec      | Active   |                                                                                      |
| DOC-OPS-057 | [`operations/closeout/design-prep-terminal-absorption.md`](../operations/closeout/design-prep-terminal-absorption.md)                                                                 | Planning  | Active   | Terminal absorption account for the retired design-prep quarry.                      |
| DOC-OPS-032 | [`operations/closeout/kernel-convergence-closeout.md`](../operations/closeout/kernel-convergence-closeout.md)                                                                         | Reference | Active   |                                                                                      |
| DOC-OPS-058 | [`operations/closeout/operational-closeout-pilot-checklist-and-dry-run.md`](../operations/closeout/operational-closeout-pilot-checklist-and-dry-run.md)                               | Planning  | Active   | Operational closeout pilot checklist and dry-run protocol                            |
| DOC-OPS-059 | [`operations/continuity/cross-dialog-continuity-protocol.md`](../operations/continuity/cross-dialog-continuity-protocol.md)                                                           | Planning  | Active   | Cross-dialog recovery contract                                                       |
| DOC-OPS-060 | [`operations/continuity/execution-checkpoint-log-template.md`](../operations/continuity/execution-checkpoint-log-template.md)                                                         | Template  | Active   | Checkpoint log template                                                              |
| DOC-OPS-033 | [`operations/decision-record-closeout-plan.md`](../operations/decision-record-closeout-plan.md)                                                                                       | Reference | Active   |                                                                                      |
| DOC-OPS-034 | [`operations/decision-record-system-audit.md`](../operations/decision-record-system-audit.md)                                                                                         | Reference | Active   |                                                                                      |
| DOC-OPS-035 | [`operations/deployment-checklist.md`](../operations/deployment-checklist.md)                                                                                                         | Spec      | Archived | Historical deployment checklist retained for portal setup traceability.              |
| DOC-OPS-036 | [`operations/notice.md`](../operations/notice.md)                                                                                                                                     | Spec      | Active   |                                                                                      |
| DOC-OPS-037 | [`operations/registry-guide.md`](../operations/registry-guide.md)                                                                                                                     | Spec      | Active   |                                                                                      |
| DOC-OPS-039 | [`operations/release/README.md`](../operations/release/README.md)                                                                                                                     | Index     | Active   |                                                                                      |
| DOC-OPS-040 | [`operations/release/gitlab-release-guide.md`](../operations/release/gitlab-release-guide.md)                                                                                         | Spec      | Active   |                                                                                      |
| DOC-OPS-041 | [`operations/release/release-notes-v0.3.0.md`](../operations/release/release-notes-v0.3.0.md)                                                                                         | Spec      | Active   |                                                                                      |
| DOC-OPS-042 | [`operations/release/release-notes-v0.3.1.md`](../operations/release/release-notes-v0.3.1.md)                                                                                         | Spec      | Draft    |                                                                                      |
| DOC-OPS-043 | [`operations/release/release-notes-v0.4.0.md`](../operations/release/release-notes-v0.4.0.md)                                                                                         | Reference | Active   |                                                                                      |

### Onboarding

| Doc ID          | Path                                                                        | Role | Status | Notes |
| --------------- | --------------------------------------------------------------------------- | ---- | ------ | ----- |
| DOC-ONBOARD-002 | [`onboarding/doc-structure.md`](../onboarding/doc-structure.md)             | Spec | Active |       |
| DOC-ONBOARD-003 | [`onboarding/getting-started.md`](../onboarding/getting-started.md)         | Spec | Active |       |
| DOC-ONBOARD-004 | [`onboarding/guidelines-overview.md`](../onboarding/guidelines-overview.md) | Spec | Active |       |
| DOC-ONBOARD-005 | [`onboarding/how-to-read.md`](../onboarding/how-to-read.md)                 | Spec | Active |       |
| DOC-ONBOARD-006 | [`onboarding/rules-overview.md`](../onboarding/rules-overview.md)           | Spec | Active |       |

### Research

| Doc ID           | Path                                                                                                        | Role     | Status   | Notes                                             |
| ---------------- | ----------------------------------------------------------------------------------------------------------- | -------- | -------- | ------------------------------------------------- |
| DOC-RESEARCH-001 | [`studies/README.md`](../studies/README.md)                                                                 | Index    | Active   |                                                   |
| DOC-RESEARCH-253 | [`studies/archive/README.md`](../studies/archive/README.md)                                                 | Index    | Archived |                                                   |
| DOC-RESEARCH-254 | [`studies/dossiers/README.md`](../studies/dossiers/README.md)                                               | Index    | Active   |                                                   |
| DOC-RESEARCH-259 | [`studies/dossiers/agent-harness-surface-map.md`](../studies/dossiers/agent-harness-surface-map.md)         | Report   | Active   |                                                   |
| DOC-RESEARCH-260 | [`studies/dossiers/docos-semantic-audit-20260608.md`](../studies/dossiers/docos-semantic-audit-20260608.md) | Report   | Active   | Evidence snapshot; not normative DocOS authority. |
| DOC-RESEARCH-255 | [`studies/dossiers/dolphindb-evaluation.md`](../studies/dossiers/dolphindb-evaluation.md)                   | Report   | Active   |                                                   |
| DOC-RESEARCH-256 | [`studies/dossiers/platform-governance-patterns.md`](../studies/dossiers/platform-governance-patterns.md)   | Report   | Active   |                                                   |
| DOC-RESEARCH-257 | [`studies/research-lifecycle.md`](../studies/research-lifecycle.md)                                         | Report   | Active   |                                                   |
| DOC-RESEARCH-258 | [`studies/templates/research-dossier.md`](../studies/templates/research-dossier.md)                         | Template | Active   |                                                   |

### Portal

| Doc ID         | Path                                      | Role  | Status | Notes                                                               |
| -------------- | ----------------------------------------- | ----- | ------ | ------------------------------------------------------------------- |
| DOC-PORTAL-001 | [`portal/README.md`](../portal/README.md) | Index | Active | Derived reader-task navigation view; not a subject authority owner. |

---

## Version History

| Version | Date       | Summary                                                                                                                         |
| ------- | ---------- | ------------------------------------------------------------------------------------------------------------------------------- |
| 1.0     | 2026-06-08 | Regenerated from [`docs/_meta/registry.toml`](../_meta/registry.toml) and [`docs/_meta/taxonomy.toml`](../_meta/taxonomy.toml). |
