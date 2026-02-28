# DI + Effect Framework - Project Status Report

- **Last Updated**: 2026-02-28
- **Status**: Active
- **Reference map**: [Overview](../../guides/data-platform/00_INTRO/02_OVERVIEW.md)

---

## Project Status

This report is based on repo evidence (tests, coverage, ADR index, package count). For freshness
signals and review obligations across docs, see [00_DOC_AUDIT.md](00_DOC_AUDIT.md).

<!-- DOC-AUTO: status_metrics -->

- Tests (latest junit): 2 total, 0 failed, 0 skipped
- Coverage (line-rate): 95.20% (source: var/reports/tests/coverage.xml)
- ADRs: 37 total (36 Accepted, 0 Draft, 1 Superseded)
- Packages: 30 under packages/
- Python support: 3.6 - 3.13 (default 3.12)
- Test run: 2026-02-28T16:17:40Z

<!-- /DOC-AUTO -->

---

## Executive Summary

- Monorepo hosts 30 packages under `packages/` with shared tooling in `scripts/`.
- Core runtime lives in `packages/di-effect-core`; extension packages live alongside core.
- SSOT governance is enforced via policy gates and pre-commit hooks (see runbook registry).
- Roadmap and release status live under [planning](../../planning/README.md) and
  [release](../../../release/README.md).

---

## Document List

### Core design documents

Large documents are split into section folders that share the parent file name (without `.md`). Use
the parent file as the entry point.

| Document                                                                                                                                                                         | Scope                                          |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------- |
| [../00/01_QUICK_START.md](../00/01_QUICK_START.md)                                                                                                                               | 30                                             |
| [../00/02_EXAMPLES_FAQ.md](../00/02_EXAMPLES_FAQ.md)                                                                                                                             | 176                                            |
| [../01/01_LAYERS_DSL.md](../01/01_LAYERS_DSL.md) + [../01/02_CONCURRENCY_GRAPH.md](../01/02_CONCURRENCY_GRAPH.md)                                                                | Architecture, concurrency model, data flow     |
| [../02/01_CORE_TYPES_SPEC.md](../02/01_CORE_TYPES_SPEC.md) + [../02/02_ADVANCED_TYPES.md](../02/02_ADVANCED_TYPES.md)                                                            | Type system, five-layer architecture, generics |
| [../03/01_CORE_TYPES_IMPLEMENTATION.md](../03/01_CORE_TYPES_IMPLEMENTATION.md) + [../03/02_DI_SYSTEM.md](../03/02_DI_SYSTEM.md) + [../03/03_UTILITIES.md](../03/03_UTILITIES.md) | Full implementation code (core modules)        |
| [../03/04_HOOKS_PLUGINS.md](../03/04_HOOKS_PLUGINS.md) + [../03/05_TESTING.md](../03/05_TESTING.md)                                                                              | Plugin system, testing standards               |
| [../04/01_COMPILATION_CACHE.md](../04/01_COMPILATION_CACHE.md) + [../04/02_LIFECYCLE_DIAGNOSTICS.md](../04/02_LIFECYCLE_DIAGNOSTICS.md)                                          | Advanced feature implementation                |
| [../05/01_IMPLEMENTATION_GUIDE.md](../05/01_IMPLEMENTATION_GUIDE.md)                                                                                                             | 180                                            |
| [adr/README.md](../../adr/README.md)                                                                                                                                             | 163                                            |
| [../../planning/README.md](../../planning/README.md)                                                                                                                             | 31                                             |

---

## ADR Summary

- Canonical list: [adr/ADR_INDEX.md](../../adr/ADR_INDEX.md).
- Status counts are tracked in the status metrics block above.

---

## Technical Architecture

### Module structure (core runtime)

```text
packages/di-effect-core/src/di_effect_core/
|-- __init__.py
|-- constants.py
|-- types.py
|-- collections/
|-- compiler/
|-- computation/
|-- concurrency/
|-- config/
|-- diagnostics/
|-- events/
|-- exceptions/
|-- graph/
|-- hooks/
|-- injector/
|-- keys/
|-- markers/
|-- normalize/
|-- optional/
|-- policy/
|-- registry/
|-- result/
|-- runtime/
|-- scope/
|-- serde/
|-- typing/
```

### High-level dependency sketch (non-exhaustive)

```mermaid
flowchart LR
  exceptions[exceptions] --> result[result]
  result --> runtime[runtime]
  runtime --> injector[injector]
  registry[registry] --> injector
  scope[scope] --> injector
  hooks[hooks] --> injector
  dep_graph[graph] --> injector
```

### Key technology stack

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

---

## Quality Assurance

### Test layout

```text
tests/
|-- unit/
|-- integration/
|-- property/
|-- e2e/
|-- benchmarks/
|-- snapshots/
```

### Gates and checks

- RUN-01: policy gates (SSOT + docs + tooling)
- RUN-90: mypy
- RUN-91: ruff lint
- RUN-92: ruff format
- RUN-94: coverage

See [05_RUNBOOK_REGISTRY.md](../../guides/reference/05_RUNBOOK_REGISTRY.md) for details.

---

## Risks and Challenges

### Technical risks

| Risk                                   | Probability | Impact | Mitigation                            |
| -------------------------------------- | ----------- | ------ | ------------------------------------- |
| Concurrency bugs are hard to reproduce | Medium      | High   | Extensive automated concurrency tests |
| Performance targets not met            | Low         | Medium | Progressive optimization, profiling   |
| Graph algorithm bottlenecks            | Low         | Low    | O(V+E) validated as acceptable        |
| ADR decision changes                   | Low         | High   | Versioning, fast rollback             |

### Delivery risks

| Risk                    | Probability | Impact | Mitigation                        |
| ----------------------- | ----------- | ------ | --------------------------------- |
| Schedule estimate drift | Medium      | Medium | Buffer in milestones              |
| Insufficient resources  | Low         | High   | Phased delivery, clear priorities |
| Testing gaps            | Medium      | High   | Tests first, policy gates         |

---

## Next Actions

- Active milestones and owners live in [planning/README.md](../../planning/README.md).
- Release status and notes live in [release/README.md](../../../release/README.md) and
  [release/CHANGELOG.md](../../../release/CHANGELOG.md).
- Doc freshness and review obligations live in [00_DOC_AUDIT.md](00_DOC_AUDIT.md).

---

## Appendix

Historical change logs and prior fix notes are maintained in release notes and ADR history.
