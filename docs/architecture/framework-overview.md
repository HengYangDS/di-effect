# Framework Overview

- **Last Updated**: 2026-04-11
- **Status**: Active
- **Reference map**: [Core Documents Index](README.md)

Project status, quick start concepts, examples, FAQ, and glossary for the DI + Effect framework.

## Documentation Audit

- **Back**: [DI + Effect Framework - Project Status Report][ref-1]

---

## Scope

This report summarizes freshness compliance for governed documentation. Rules are defined in
[`.config/tooling/docs/governance.toml`](../../.config/tooling/docs/governance.toml) and enforced by
`di-effect docs check quality doc-freshness`.

<!-- DOC-AUTO: doc_freshness_audit -->

- Governed docs: 519
- Stale (age): 0
- Missing metadata: 58

| Path                                                                                              | Class | Last Updated | Age (days) | Issue            |
| ------------------------------------------------------------------------------------------------- | ----- | ------------ | ---------- | ---------------- |
| docs/adr/accepted/adr-001-immutability.md                                                         | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-002-effect-five-layer.md                                                    | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-003-effect-standardization.md                                               | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-004-di-run-return.md                                                        | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-005-scope-abstraction.md                                                    | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-006-constructor-injection.md                                                | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-007-exceptions-implementation.md                                            | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-008-backports-integration.md                                                | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-009-type-variable-management.md                                             | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-010-async-processing.md                                                     | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-011-observability-strategy.md                                               | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-012-thread-safety.md                                                        | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-013-progressive-compilation.md                                              | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-014-parallel-resolution.md                                                  | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-015-opentelemetry.md                                                        | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-016-global-cache.md                                                         | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-017-hkt-simulation.md                                                       | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-018-graph-persistence.md                                                    | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-020-enterprise-architecture.md                                              | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-021-config-dsl-syntax-sugar.md                                              | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-022-operator-overloading.md                                                 | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-023-result-type-definition.md                                               | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-024-result-extensions.md                                                    | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-025-optional-dependencies.md                                                | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-026-serialization-strategy.md                                               | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-027-hook-contracts.md                                                       | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-028-error-channel-policy.md                                                 | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-029-mapbackend-strategy.md                                                  | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-030-dependency-key-policy.md                                                | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-031-field-capability-absorption.md                                          | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-032-python-portability-boundary.md                                          | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-033-dependency-cycle-policy.md                                              | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-034-pipeline-dsl-specification.md                                           | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-035-orchestration-adapter-contract.md                                       | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-036-resource-limits-placement.md                                            | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-037-ir-foundation-and-audit-envelope.md                                     | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-038-repo-ontology-and-projection-control-plane.md                           | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-040-package-topology-and-canonical-host-convergence.md                      | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md                            | core  | missing      |            | missing metadata |
| docs/adr/archive/adr-019-visualization.md                                                         | core  | missing      |            | missing metadata |
| docs/adr/templates/adr-template.md                                                                | core  | missing      |            | missing metadata |
| docs/dec/accepted/dec-001-open-spec-governance.md                                                 | core  | missing      |            | missing metadata |
| docs/dec/accepted/dec-003-architecture-tooling-likec4.md                                          | core  | missing      |            | missing metadata |
| docs/dec/accepted/dec-004-architecture-checks-python.md                                           | core  | missing      |            | missing metadata |
| docs/dec/accepted/dec-008-openspec-only-sdd-toolchain.md                                          | core  | missing      |            | missing metadata |
| docs/dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md             | core  | missing      |            | missing metadata |
| docs/dec/accepted/dec-010-whole-repo-structural-compression-and-reuse-first-execution.md          | core  | missing      |            | missing metadata |
| docs/dec/accepted/dec-011-single-command-plane-and-directive-driven-convergence.md                | core  | missing      |            | missing metadata |
| docs/dec/archive/dec-002-architecture-tooling-structurizr.md                                      | core  | missing      |            | missing metadata |

<!-- /DOC-AUTO -->

---

## How to use

- Run `di-effect docs auto-blocks` to refresh this report.
- Run `di-effect docs check quality doc-freshness --all` for full enforcement.

---

## DI + Effect Framework - Project Status Report

### Project Status

This report is based on retained repo evidence (tests, coverage, ADR index, package count). Treat
test and coverage lines as current only when the retained report commit matches the checkout or
branch tip under review. For freshness signals and review obligations across docs, see
[Documentation Audit](#documentation-audit).

<!-- DOC-AUTO: status_metrics -->

- Test collection: collection summary unavailable
- Test scope: scope unavailable

<!-- /DOC-AUTO -->

### Executive Summary

- Monorepo packages live under [`packages/`](../../packages/) (see inventory below); shared tooling
  lives in command-plane entries.
- The repository carries two derived package tracks under one kernel: the self-hosting repository
  system and the `di-effect` capability system. Shared substrate and boundary shells are defined in
  [ADR-041](../adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md).
- Core runtime lives in [`packages/di-effect-core`](../../packages/di-effect-core/README.md);
  extension packages live alongside core.
- SSOT governance is enforced via policy gates and pre-commit hooks (see
  [Runbook Registry](../guides/reference/runbook-registry.md)).
- Roadmap and release status live under [planning](../planning/README.md) and
  [release](../operations/release/README.md).

### Kernel Summary

- The repository is governed by one kernel:

  ```text
  tao -> subject -> contract -> ir -> transition -> inscription -> chronicle -> evolve
  ```

- The system rail and the `di-effect` capability rail share that kernel; they do not define separate
  truth centers.
- [`system/tao.md`](../../system/tao.md) carries source judgment and constitution.
- [`openspec/specs/README.md`](../../openspec/specs/README.md) and
  [`openspec/changes/README.md`](../../openspec/changes/README.md) carry live behavior and change
  intent.
- [ADRs](../adr/README.md) compress durable architecture and ontology decisions;
  [DECs](../dec/README.md) compress durable operational, tooling, and collaboration decisions.
- Chronicle and proof artifacts record what actually happened; reports and inventories remain
  projections.

### Kernel Reading Order

1. [Tao Source Text](../../system/tao.md)
1. [BP-023: Subject-Transition Kernel Blueprint][ref-2]
1. ADR-039: Unified Subject-Transition Kernel and Docker-First Local Persistence ([source][ref-3])
1. [ADR-041: MECE Package Ontology and Extension Modes][ref-4]
1. [DEC-009: Worktree-First Local Collaboration and GitLab Projection][ref-5]
1. [BP-024: Full Mechanism Coverage and Convergence Map][ref-6]
1. [BP-025: Kernel Convergence and Residue Erasure][ref-7]

### Package Inventory (auto-generated)

<!-- DOC-AUTO: package_inventory -->

| Package                   | Location                                                                               |
| ------------------------- | -------------------------------------------------------------------------------------- |
| `di-effect-adapters`      | [`packages/di-effect-adapters`](../../packages/di-effect-adapters/README.md)           |
| `di-effect-ai`            | [`packages/di-effect-ai`](../../packages/di-effect-ai/README.md)                       |
| `di-effect-cli`           | [`packages/di-effect-cli`](../../packages/di-effect-cli/README.md)                     |
| `di-effect-compat`        | [`packages/di-effect-compat`](../../packages/di-effect-compat/README.md)               |
| `di-effect-contracts`     | [`packages/di-effect-contracts`](../../packages/di-effect-contracts/README.md)         |
| `di-effect-core`          | [`packages/di-effect-core`](../../packages/di-effect-core/README.md)                   |
| `di-effect-data`          | [`packages/di-effect-data`](../../packages/di-effect-data/README.md)                   |
| `di-effect-governance`    | [`packages/di-effect-governance`](../../packages/di-effect-governance/README.md)       |
| `di-effect-observability` | [`packages/di-effect-observability`](../../packages/di-effect-observability/README.md) |
| `di-effect-orchestration` | [`packages/di-effect-orchestration`](../../packages/di-effect-orchestration/README.md) |
| `di-effect-security`      | [`packages/di-effect-security`](../../packages/di-effect-security/README.md)           |
| `di-effect-stdlib`        | [`packages/di-effect-stdlib`](../../packages/di-effect-stdlib/README.md)               |
| `di-effect-surface`       | [`packages/di-effect-surface`](../../packages/di-effect-surface/README.md)             |
| `di-effect-test`          | [`packages/di-effect-test`](../../packages/di-effect-test/README.md)                   |
| `di-effect-tooling`       | [`packages/di-effect-tooling`](../../packages/di-effect-tooling/README.md)             |

<!-- /DOC-AUTO -->

The inventory above is the physical current state. Do not treat every current package directory as
final ontology. Target-state package compaction, shared shells, and residue retirement are defined
by [ADR-041](../adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md) and
[BP-025](../operations/blueprint/bp-025-kernel-convergence-and-residue-erasure.md).

### Document List

#### Core design documents

Large documents are split into section folders that share the parent file name (without `.md`). Use
the parent file as the entry point.

| Document                                                                                                                                                                                                                                                                                 | Scope                                          |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------- |
| [Quick Start Guide](#quick-start)                                                                                                                                                                                                                                                        | 26                                             |
| [Examples and FAQ](#examples-and-faq)                                                                                                                                                                                                                                                    | 158                                            |
| [Architecture Layers and DSL](architecture-layers.md) + [Module Dependencies and Extensions](architecture-layers/module-dependencies-and-extensions.md)                                                                                                                                  | Architecture, concurrency model, data flow     |
| [Core Type System Specification](type-system.md) + [Supporting Types](type-system/computation-injector-and-supporting-types.md)                                                                                                                                                          | Type system, five-layer architecture, generics |
| [Core Type Implementation](implementation-reference/core-type-implementation.md) + [Dependency Injection System Implementation](implementation-reference/dependency-injection-system-implementation.md) + [Utility Implementations](implementation-reference/utility-implementations.md) | Core implementation modules                    |
| [Hooks and Plugin System](implementation-reference/hooks-and-plugin-system.md) + [Testing and Acceptance Standards](implementation-reference/testing-and-acceptance-standards.md)                                                                                                        | Plugin system, testing standards               |
| [Compilation Optimization and Caching](lifecycle-and-diagnostics.md#compilation-optimization-and-caching) + [Lifecycle and Diagnostics](lifecycle-and-diagnostics-runtime.md)                                                                                                            | Performance and diagnostics implementation     |
| [Implementation Guide](implementation-roadmap.md)                                                                                                                                                                                                                                        | 178                                            |
| [Architecture Decision Records (ADR)](../adr/README.md)                                                                                                                                                                                                                                  | 205                                            |
| [Planning Directory](../planning/README.md)                                                                                                                                                                                                                                              | 107                                            |

### ADR Summary

- Canonical list: [ADR Index](../adr/adr-index.md).
- Status counts are tracked in the status metrics block above.

### Technical Architecture

#### Module structure (core runtime)

Source: [`packages/di-effect-core/src/di_effect_core`][ref-8] (auto-generated).

<!-- DOC-AUTO: core_module_tree -->

<!-- /DOC-AUTO -->

#### High-level dependency sketch (non-exhaustive)

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  exceptions["exceptions"] --> result["result"]
  result --> runtime["runtime"]
  runtime --> injector["injector"]
  registry["registry"] --> injector
  scope["scope"] --> injector
  hooks["hooks"] --> injector
  dep_graph["graph"] --> injector
```

#### Key technology stack

| Area             | Technology                                                    | Purpose                   | Notes               |
| ---------------- | ------------------------------------------------------------- | ------------------------- | ------------------- |
| Core             | [di-effect-compat](../../packages/di-effect-compat/README.md) | Compatibility shims       | Internal dependency |
| Core             | typing-extensions                                             | Typing support            | Required            |
| Core             | packaging                                                     | Version/metadata handling | Required            |
| Data structures  | pyrsistent                                                    | Persistent collections    | Required            |
| Plugin runtime   | pluggy                                                        | Hook system               | Required            |
| Laziness         | lazy-object-proxy                                             | Lazy wrappers             | Required            |
| Caching          | cachetools                                                    | Plan cache and TTLs       | Required            |
| Graph (optional) | networkx                                                      | Graph analysis            | `graph` extra       |
| Perf (optional)  | makefun                                                       | Signature preservation    | `makefun` extra     |
| Serde (optional) | orjson                                                        | Faster JSON               | `orjson` extra      |
| Wrapping (opt)   | wrapt                                                         | Decorator helpers         | `wrapt` extra       |

### Quality Assurance

#### Test layout

<!-- DOC-AUTO: test_layout_tree -->

<!-- /DOC-AUTO -->

#### Gates and checks

- RUN-01: policy gates (SSOT + docs + tooling)
- RUN-90: mypy
- RUN-91: ruff lint
- RUN-92: ruff format
- RUN-94: coverage

See [Runbook Registry](../guides/reference/runbook-registry.md) for details.

### Risks and Challenges

#### Technical risks

| Risk                                   | Probability | Impact | Mitigation                            |
| -------------------------------------- | ----------- | ------ | ------------------------------------- |
| Concurrency bugs are hard to reproduce | Medium      | High   | Extensive automated concurrency tests |
| Performance targets not met            | Low         | Medium | Progressive optimization, profiling   |
| Graph algorithm bottlenecks            | Low         | Low    | O(V+E) validated as acceptable        |
| ADR decision changes                   | Low         | High   | Versioning, fast rollback             |

#### Delivery risks

| Risk                    | Probability | Impact | Mitigation                        |
| ----------------------- | ----------- | ------ | --------------------------------- |
| Schedule estimate drift | Medium      | Medium | Buffer in milestones              |
| Insufficient resources  | Low         | High   | Phased delivery, clear priorities |
| Testing gaps            | Medium      | High   | Tests first, policy gates         |

### Next Actions

- Active milestones and owners live in [Planning Directory](../planning/README.md).
- Release status and notes live in [Release Hub](../operations/release/README.md) and
  [Changelog](../operations/release/CHANGELOG.md).
- Doc freshness and review obligations live in [Documentation Audit](#documentation-audit).

### Appendix

Historical change logs and prior fix notes are maintained in release notes and ADR history.

---

## Section Index

This entry point keeps stable anchors and links to focused section files.

- [Minimal Onboarding Path (Week 1)][ref-9]
- [Why This Framework][ref-10]
- [Core Concepts](framework-overview-foundations-and-concepts.md#core-concepts)
- [Quick Start](framework-overview-quick-start-and-api-reference.md#quick-start)
- [ADR Decision Summary][ref-11]
- [API Reference](framework-overview-quick-start-and-api-reference.md#api-reference)
- [Quick Start Guide](framework-overview-quick-start-and-examples.md#quick-start-guide)
- [Examples and FAQ](framework-overview-quick-start-and-examples.md#examples-and-faq)
- [Examples and FAQ Appendix][ref-12]

---

## Minimal Onboarding Path (Week 1)

Complete section: [Minimal Onboarding Path (Week 1)][ref-13].

---

## Why This Framework

Complete section:
[Why This Framework](framework-overview-foundations-and-concepts.md#why-this-framework).

---

## Core Concepts

Complete section: [Core Concepts](framework-overview-foundations-and-concepts.md#core-concepts).

---

## Quick Start

Complete section: [Quick Start](framework-overview-quick-start-and-api-reference.md#quick-start).

---

## ADR Decision Summary

Complete section: [ADR Decision Summary][ref-14].

---

## API Reference

Complete section:
[API Reference](framework-overview-quick-start-and-api-reference.md#api-reference).

---

## Quick Start Guide

Complete section:
[Quick Start Guide](framework-overview-quick-start-and-examples.md#quick-start-guide).

---

## Examples and FAQ

Complete section:
[Examples and FAQ](framework-overview-quick-start-and-examples.md#examples-and-faq).

---

## Examples and FAQ Appendix

Complete section: [Examples and FAQ Appendix][ref-15].

[ref-1]: #di--effect-framework---project-status-report
[ref-10]: framework-overview-foundations-and-concepts.md#why-this-framework
[ref-11]: framework-overview-quick-start-and-api-reference.md#adr-decision-summary
[ref-12]: framework-overview-quick-start-and-examples.md#examples-and-faq-appendix
[ref-13]: framework-overview-foundations-and-concepts.md#minimal-onboarding-path-week-1
[ref-14]: framework-overview-quick-start-and-api-reference.md#adr-decision-summary
[ref-15]: framework-overview-quick-start-and-examples.md#examples-and-faq-appendix
[ref-2]: ../operations/blueprint/bp-023-subject-transition-kernel-blueprint.md
[ref-3]: ../adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md
[ref-4]: ../adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md
[ref-5]: ../dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md
[ref-6]: ../operations/blueprint/bp-024-full-mechanism-coverage-and-convergence-map.md
[ref-7]: ../operations/blueprint/bp-025-kernel-convergence-and-residue-erasure.md
[ref-8]: ../../packages/di-effect-core/src/di_effect_core
[ref-9]: framework-overview-foundations-and-concepts.md#minimal-onboarding-path-week-1
