# Framework Overview

- **Last Updated**: 2026-04-11
- **Status**: Active
- **Reference map**: [Core Documents Index](README.md)

Project status, quick start concepts, examples, FAQ, and glossary for the DI + Effect framework.

## Documentation Audit

- **Back**: [DI + Effect Framework - Project Status Report](#di--effect-framework---project-status-report)

______________________________________________________________________

## Scope

This report summarizes freshness compliance for governed documentation. Rules are defined in
[`.config/tooling/docs/governance.toml`](../../.config/tooling/docs/governance.toml) and enforced by
`python -m scripts.checks.check_doc_freshness`.

<!-- DOC-AUTO: doc_freshness_audit -->

- Governed docs: 370
- Stale (age): 0
- Missing metadata: 0
- All governed docs are within freshness windows.

<!-- /DOC-AUTO -->

______________________________________________________________________

## How to use

- Run `python -m scripts.maintenance.update_doc_auto_blocks` to refresh this report.
- Run `python -m scripts.checks.check_doc_freshness --all` for full enforcement.

______________________________________________________________________

## DI + Effect Framework - Project Status Report

### Project Status

This report is based on retained repo evidence (tests, coverage, ADR index, package count). Treat
test and coverage lines as current only when the retained report commit matches the checkout or
branch tip under review. For freshness signals and review obligations across docs, see
[Documentation Audit](#documentation-audit).

<!-- DOC-AUTO: status_metrics -->

- Tests (latest junit): 7 total, 0 failed, 0 errors, 0 skipped
- Test collection: collection summary unavailable
- Coverage (line-rate): unknown vs fail-under 95.00% (threshold unknown)
- ADRs: 40 total (40 Accepted, 0 Draft, 0 Superseded)
- Packages: 32 under packages/
- Python support: 3.6 - 3.13 (default 3.12)
- Test evidence: passed, end 2026-04-08T07:04:39Z, report commit cdf0a5b61, report dirty true

<!-- /DOC-AUTO -->

### Executive Summary

- Monorepo packages live under [`packages/`](../../packages/) (see inventory below); shared tooling
  lives in [`scripts/`](../../scripts/).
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

- The repository is governed by one kernel: `tao -> subject -> contract -> ir -> transition -> inscription -> chronicle -> evolve`.
- The system rail and the `di-effect` capability rail share that kernel; they do not define separate truth centers.
- [`system/tao.md`](../../system/tao.md) carries source judgment and constitution.
- [`openspec/specs/README.md`](../../openspec/specs/README.md) and [`openspec/changes/README.md`](../../openspec/changes/README.md) carry live behavior and change intent.
- [ADRs](../adr/README.md) compress durable architecture and ontology decisions; [DECs](../dec/README.md) compress durable operational, tooling, and collaboration decisions.
- Chronicle and proof artifacts record what actually happened; reports and inventories remain projections.

### Kernel Reading Order

1. [Tao Source Text](../../system/tao.md)
1. [BP-023: Subject-Transition Kernel Blueprint](../operations/blueprint/bp-023-claim-centric-living-system-blueprint.md)
1. [ADR-039: Unified Subject-Transition Kernel and Docker-First Local Persistence](../adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md)
1. [ADR-041: MECE Package Ontology and Extension Modes](../adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md)
1. [DEC-009: Worktree-First Local Collaboration and GitLab Projection](../dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md)
1. [BP-024: Full Mechanism Coverage and Convergence Map](../operations/blueprint/bp-024-full-mechanism-coverage-and-convergence-map.md)
1. [BP-025: Kernel Convergence and Residue Erasure](../operations/blueprint/bp-025-kernel-convergence-and-residue-erasure.md)

### Package Inventory (auto-generated)

<!-- DOC-AUTO: package_inventory -->

| Package                   | Path                                                                                   |
| ------------------------- | -------------------------------------------------------------------------------------- |
| `di-effect-ai`            | [`packages/di-effect-ai`](../../packages/di-effect-ai/README.md)                       |
| `di-effect-api`           | [`packages/di-effect-api`](../../packages/di-effect-api/README.md)                     |
| `di-effect-async`         | [`packages/di-effect-async`](../../packages/di-effect-async/README.md)                 |
| `di-effect-cli`           | [`packages/di-effect-cli`](../../packages/di-effect-cli/README.md)                     |
| `di-effect-cloud`         | [`packages/di-effect-cloud`](../../packages/di-effect-cloud/README.md)                 |
| `di-effect-collections`   | [`packages/di-effect-collections`](../../packages/di-effect-collections/README.md)     |
| `di-effect-compat`        | [`packages/di-effect-compat`](../../packages/di-effect-compat/README.md)               |
| `di-effect-contracts`     | [`packages/di-effect-contracts`](../../packages/di-effect-contracts/README.md)         |
| `di-effect-core`          | [`packages/di-effect-core`](../../packages/di-effect-core/README.md)                   |
| `di-effect-data`          | [`packages/di-effect-data`](../../packages/di-effect-data/README.md)                   |
| `di-effect-dataeng`       | [`packages/di-effect-dataeng`](../../packages/di-effect-dataeng/README.md)             |
| `di-effect-dataframe`     | [`packages/di-effect-dataframe`](../../packages/di-effect-dataframe/README.md)         |
| `di-effect-db`            | [`packages/di-effect-db`](../../packages/di-effect-db/README.md)                       |
| `di-effect-distributed`   | [`packages/di-effect-distributed`](../../packages/di-effect-distributed/README.md)     |
| `di-effect-events`        | [`packages/di-effect-events`](../../packages/di-effect-events/README.md)               |
| `di-effect-fp`            | [`packages/di-effect-fp`](../../packages/di-effect-fp/README.md)                       |
| `di-effect-governance`    | [`packages/di-effect-governance`](../../packages/di-effect-governance/README.md)       |
| `di-effect-observability` | [`packages/di-effect-observability`](../../packages/di-effect-observability/README.md) |
| `di-effect-orchestration` | [`packages/di-effect-orchestration`](../../packages/di-effect-orchestration/README.md) |
| `di-effect-perf`          | [`packages/di-effect-perf`](../../packages/di-effect-perf/README.md)                   |
| `di-effect-reactive`      | [`packages/di-effect-reactive`](../../packages/di-effect-reactive/README.md)           |
| `di-effect-saga`          | [`packages/di-effect-saga`](../../packages/di-effect-saga/README.md)                   |
| `di-effect-security`      | [`packages/di-effect-security`](../../packages/di-effect-security/README.md)           |
| `di-effect-serialization` | [`packages/di-effect-serialization`](../../packages/di-effect-serialization/README.md) |
| `di-effect-stdlib`        | [`packages/di-effect-stdlib`](../../packages/di-effect-stdlib/README.md)               |
| `di-effect-stream`        | [`packages/di-effect-stream`](../../packages/di-effect-stream/README.md)               |
| `di-effect-system`        | [`packages/di-effect-system`](../../packages/di-effect-system/README.md)               |
| `di-effect-test`          | [`packages/di-effect-test`](../../packages/di-effect-test/README.md)                   |
| `di-effect-text`          | [`packages/di-effect-text`](../../packages/di-effect-text/README.md)                   |
| `di-effect-tooling`       | [`packages/di-effect-tooling`](../../packages/di-effect-tooling/README.md)             |
| `di-effect-validators`    | [`packages/di-effect-validators`](../../packages/di-effect-validators/README.md)       |
| `di-effect-web`           | [`packages/di-effect-web`](../../packages/di-effect-web/README.md)                     |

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
| [Architecture Decision Records (ADR)](../adr/README.md)                                                                                                                                                                                                                                  | 202                                            |
| [Planning Directory](../planning/README.md)                                                                                                                                                                                                                                              | 61                                             |

### ADR Summary

- Canonical list: [ADR Index (di-effect-core)](../adr/adr-index.md).
- Status counts are tracked in the status metrics block above.

### Technical Architecture

#### Module structure (core runtime)

Source: [`packages/di-effect-core/src/di_effect_core`](../../packages/di-effect-core/src/di_effect_core) (auto-generated).

<!-- DOC-AUTO: core_module_tree -->

```text
di_effect_core/
  collections/
  compiler/
  computation/
  concurrency/
  config/
  diagnostics/
  events/
  exceptions/
  graph/
  hooks/
  injector/
  keys/
  markers/
  normalize/
  optional/
  policy/
  registry/
  result/
  runtime/
  scope/
  serde/
  typing/
  __init__.py
  constants.py
  py.typed
  types.py
```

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

```text
tests/
  benchmarks/
  e2e/
  integration/
  property/
  snapshots/
  unit/
  __init__.py
  _allure.py
  _connector_test_support.py
  _factories.py
  _snapshots.py
  allure_categories.json
  conftest.py
```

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

______________________________________________________________________

## Section Index

This entry point keeps stable anchors and links to focused section files.

- [Minimal Onboarding Path (Week 1)](framework-overview-foundations-and-concepts.md#minimal-onboarding-path-week-1)
- [Why This Framework](framework-overview-foundations-and-concepts.md#why-this-framework)
- [Core Concepts](framework-overview-foundations-and-concepts.md#core-concepts)
- [Quick Start](framework-overview-quick-start-and-api-reference.md#quick-start)
- [ADR Decision Summary](framework-overview-quick-start-and-api-reference.md#adr-decision-summary)
- [API Reference](framework-overview-quick-start-and-api-reference.md#api-reference)
- [Quick Start Guide](framework-overview-quick-start-and-examples.md#quick-start-guide)
- [Examples and FAQ](framework-overview-quick-start-and-examples.md#examples-and-faq)
- [Examples and FAQ Appendix](framework-overview-quick-start-and-examples.md#examples-and-faq-appendix)

______________________________________________________________________

## Minimal Onboarding Path (Week 1)

Complete section: [Minimal Onboarding Path (Week 1)](framework-overview-foundations-and-concepts.md#minimal-onboarding-path-week-1).

______________________________________________________________________

## Why This Framework

Complete section: [Why This Framework](framework-overview-foundations-and-concepts.md#why-this-framework).

______________________________________________________________________

## Core Concepts

Complete section: [Core Concepts](framework-overview-foundations-and-concepts.md#core-concepts).

______________________________________________________________________

## Quick Start

Complete section: [Quick Start](framework-overview-quick-start-and-api-reference.md#quick-start).

______________________________________________________________________

## ADR Decision Summary

Complete section: [ADR Decision Summary](framework-overview-quick-start-and-api-reference.md#adr-decision-summary).

______________________________________________________________________

## API Reference

Complete section: [API Reference](framework-overview-quick-start-and-api-reference.md#api-reference).

______________________________________________________________________

## Quick Start Guide

Complete section: [Quick Start Guide](framework-overview-quick-start-and-examples.md#quick-start-guide).

______________________________________________________________________

## Examples and FAQ

Complete section: [Examples and FAQ](framework-overview-quick-start-and-examples.md#examples-and-faq).

______________________________________________________________________

## Examples and FAQ Appendix

Complete section: [Examples and FAQ Appendix](framework-overview-quick-start-and-examples.md#examples-and-faq-appendix).
