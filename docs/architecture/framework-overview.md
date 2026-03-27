# Framework Overview

- **Last Updated**: 2026-03-23
- **Status**: Active

Project status, quick start concepts, examples, FAQ, and glossary for the DI + Effect framework.

## Documentation Audit

- **Back**: [DI + Effect Framework - Project Status Report](#di--effect-framework---project-status-report)

---

## Scope

This report summarizes freshness compliance for governed documentation. Rules are defined in
`.config/tooling/docs/governance.toml` and enforced by
`python -m scripts.checks.check_doc_freshness`.

<!-- DOC-AUTO: doc_freshness_audit -->

- Governed docs: 363
- Stale (age): 0
- Missing metadata: 1

| Path                                                    | Class | Last Updated | Age (days) | Issue            |
| ------------------------------------------------------- | ----- | ------------ | ---------- | ---------------- |
| docs/studies/legacy-control-plane-operating-model-v1.md | core  | missing      |            | missing metadata |

<!-- /DOC-AUTO -->

---

## How to use

- Run `python -m scripts.maintenance.update_doc_auto_blocks` to refresh this report.
- Run `python -m scripts.checks.check_doc_freshness --all` for full enforcement.

---

## DI + Effect Framework - Project Status Report

### Project Status

This report is based on retained repo evidence (tests, coverage, ADR index, package count). Treat
test and coverage lines as current only when the retained report commit matches current `HEAD`. For
freshness signals and review obligations across docs, see
[Documentation Audit](#documentation-audit).

<!-- DOC-AUTO: status_metrics -->

- Tests (latest junit): 429 total, 2 failed, 0 errors, 0 skipped
- Test collection: collection summary unavailable
- Coverage (line-rate): 86.43% vs fail-under 95.00% (below threshold)
- ADRs: 37 total (37 Accepted, 0 Draft, 0 Superseded)
- Packages: 31 under packages/
- Python support: 3.6 - 3.13 (default 3.12)
- Test evidence: failed, end 2026-03-10T11:53:46Z, report commit d4c5e3ef, current head 588dd121, report dirty true, stale vs current HEAD

<!-- /DOC-AUTO -->

### Executive Summary

- Monorepo packages live under `packages/` (see inventory below); shared tooling lives in
  `scripts/`.
- Core runtime lives in `packages/di-effect-core`; extension packages live alongside core.
- SSOT governance is enforced via policy gates and pre-commit hooks (see runbook registry).
- Roadmap and release status live under [planning](../planning/README.md) and
  [release](../operations/release/README.md).

### Package Inventory (auto-generated)

<!-- DOC-AUTO: package_inventory -->

| Package                   | Path                             |
| ------------------------- | -------------------------------- |
| `di-effect-ai`            | packages/di-effect-ai            |
| `di-effect-api`           | packages/di-effect-api           |
| `di-effect-async`         | packages/di-effect-async         |
| `di-effect-cli`           | packages/di-effect-cli           |
| `di-effect-cloud`         | packages/di-effect-cloud         |
| `di-effect-collections`   | packages/di-effect-collections   |
| `di-effect-compat`        | packages/di-effect-compat        |
| `di-effect-core`          | packages/di-effect-core          |
| `di-effect-data`          | packages/di-effect-data          |
| `di-effect-dataeng`       | packages/di-effect-dataeng       |
| `di-effect-dataframe`     | packages/di-effect-dataframe     |
| `di-effect-db`            | packages/di-effect-db            |
| `di-effect-distributed`   | packages/di-effect-distributed   |
| `di-effect-events`        | packages/di-effect-events        |
| `di-effect-fp`            | packages/di-effect-fp            |
| `di-effect-governance`    | packages/di-effect-governance    |
| `di-effect-observability` | packages/di-effect-observability |
| `di-effect-orchestration` | packages/di-effect-orchestration |
| `di-effect-perf`          | packages/di-effect-perf          |
| `di-effect-reactive`      | packages/di-effect-reactive      |
| `di-effect-saga`          | packages/di-effect-saga          |
| `di-effect-security`      | packages/di-effect-security      |
| `di-effect-serialization` | packages/di-effect-serialization |
| `di-effect-stdlib`        | packages/di-effect-stdlib        |
| `di-effect-stream`        | packages/di-effect-stream        |
| `di-effect-system`        | packages/di-effect-system        |
| `di-effect-test`          | packages/di-effect-test          |
| `di-effect-text`          | packages/di-effect-text          |
| `di-effect-tooling`       | packages/di-effect-tooling       |
| `di-effect-validators`    | packages/di-effect-validators    |
| `di-effect-web`           | packages/di-effect-web           |

<!-- /DOC-AUTO -->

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
| [Compilation Optimization and Caching](lifecycle-and-diagnostics.md#compilation-optimization-and-caching) + [Lifecycle and Diagnostics](lifecycle-and-diagnostics.md#lifecycle-and-diagnostics)                                                                                          | Performance and diagnostics implementation     |
| [Implementation Guide](implementation-roadmap.md)                                                                                                                                                                                                                                        | 178                                            |
| [Architecture Decision Records (ADR)](../adr/README.md)                                                                                                                                                                                                                                  | 175                                            |
| [Planning Directory](../planning/README.md)                                                                                                                                                                                                                                              | 61                                             |

### ADR Summary

- Canonical list: [ADR Index (di-effect-core)](../adr/adr-index.md).
- Status counts are tracked in the status metrics block above.

### Technical Architecture

#### Module structure (core runtime)

Source: `packages/di-effect-core/src/di_effect_core` (auto-generated).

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

| Area             | Technology        | Purpose                   | Notes               |
| ---------------- | ----------------- | ------------------------- | ------------------- |
| Core             | di-effect-compat  | Compatibility shims       | Internal dependency |
| Core             | typing-extensions | Typing support            | Required            |
| Core             | packaging         | Version/metadata handling | Required            |
| Data structures  | pyrsistent        | Persistent collections    | Required            |
| Plugin runtime   | pluggy            | Hook system               | Required            |
| Laziness         | lazy-object-proxy | Lazy wrappers             | Required            |
| Caching          | cachetools        | Plan cache and TTLs       | Required            |
| Graph (optional) | networkx          | Graph analysis            | `graph` extra       |
| Perf (optional)  | makefun           | Signature preservation    | `makefun` extra     |
| Serde (optional) | orjson            | Faster JSON               | `orjson` extra      |
| Wrapping (opt)   | wrapt             | Decorator helpers         | `wrapt` extra       |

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
  _connectors_helpers.py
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

---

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

---

## Minimal Onboarding Path (Week 1)

Complete section: [Minimal Onboarding Path (Week 1)](framework-overview-foundations-and-concepts.md#minimal-onboarding-path-week-1).

---

## Why This Framework

Complete section: [Why This Framework](framework-overview-foundations-and-concepts.md#why-this-framework).

---

## Core Concepts

Complete section: [Core Concepts](framework-overview-foundations-and-concepts.md#core-concepts).

---

## Quick Start

Complete section: [Quick Start](framework-overview-quick-start-and-api-reference.md#quick-start).

---

## ADR Decision Summary

Complete section: [ADR Decision Summary](framework-overview-quick-start-and-api-reference.md#adr-decision-summary).

---

## API Reference

Complete section: [API Reference](framework-overview-quick-start-and-api-reference.md#api-reference).

---

## Quick Start Guide

Complete section: [Quick Start Guide](framework-overview-quick-start-and-examples.md#quick-start-guide).

---

## Examples and FAQ

Complete section: [Examples and FAQ](framework-overview-quick-start-and-examples.md#examples-and-faq).

---

## Examples and FAQ Appendix

Complete section: [Examples and FAQ Appendix](framework-overview-quick-start-and-examples.md#examples-and-faq-appendix).
