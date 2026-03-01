# DI + Effect Framework - Project Status Report

- **Last Updated**: 2026-03-01
- **Status**: Active
- **Reference map**: [Core Index](../README.md)

---

## Project Status

This report is based on repo evidence (tests, coverage, ADR index, package count). For freshness
signals and review obligations across docs, see [00 Documentation Audit](00_DOC_AUDIT.md).

<!-- DOC-AUTO: status_metrics -->

- Tests (latest junit): unknown total, unknown failed, unknown skipped
- Coverage (line-rate): unknown (source: var/reports/tests/coverage.xml)
- ADRs: 36 total (36 Accepted, 0 Draft, 0 Superseded)
- Packages: 30 under packages/
- Python support: 3.6 - 3.13 (default 3.12)
- Test run: unknown

<!-- /DOC-AUTO -->

---

## Executive Summary

- Monorepo packages live under `packages/` (see inventory below); shared tooling lives in
  `scripts/`.
- Core runtime lives in `packages/di-effect-core`; extension packages live alongside core.
- SSOT governance is enforced via policy gates and pre-commit hooks (see runbook registry).
- Roadmap and release status live under [planning](../../planning/README.md) and
  [release](../../../release/README.md).

---

## Package Inventory (auto-generated)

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
| `di-effect-validators`    | packages/di-effect-validators    |
| `di-effect-web`           | packages/di-effect-web           |

<!-- /DOC-AUTO -->

---

## Document List

### Core design documents

Large documents are split into section folders that share the parent file name (without `.md`). Use
the parent file as the entry point.

| Document                                                                                                                                                                                            | Scope                                          |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------- |
| [00 Quick Start Guide](01_QUICK_START.md)                                                                                                                                                           | 26                                             |
| [00 Examples and FAQ](02_EXAMPLES_FAQ.md)                                                                                                                                                           | 158                                            |
| [01 Architecture Layers and DSL](../01/01_LAYERS_DSL.md) + [01 Module Dependencies and Extensions](../01/02_CONCURRENCY_GRAPH.md)                                                                   | Architecture, concurrency model, data flow     |
| [02 Core Type System Specification](../02/01_CORE_TYPES_SPEC.md) + [02 Type Constraints and Generics](../02/02_ADVANCED_TYPES.md)                                                                   | Type system, five-layer architecture, generics |
| [03 Core Type Implementation](../03/01_CORE_TYPES_IMPLEMENTATION.md) + [03 Dependency Injection System Implementation](../03/02_DI_SYSTEM.md) + [03 Utility Implementations](../03/03_UTILITIES.md) | Core implementation modules                    |
| [03 Hooks and Plugin System](../03/04_HOOKS_PLUGINS.md) + [03 Testing and Acceptance Standards](../03/05_TESTING.md)                                                                                | Plugin system, testing standards               |
| [04 Compilation Optimization and Caching](../04/01_COMPILATION_CACHE.md) + [04 Lifecycle and Diagnostics](../04/02_LIFECYCLE_DIAGNOSTICS.md)                                                        | Performance and diagnostics implementation     |
| [05 Implementation Guide](../05/01_IMPLEMENTATION_GUIDE.md)                                                                                                                                         | 178                                            |
| [Architecture Decision Records (ADR)](../../adr/README.md)                                                                                                                                          | 169                                            |
| [Planning Directory](../../planning/README.md)                                                                                                                                                      | 29                                             |

---

## ADR Summary

- Canonical list: [ADR Index (di-effect-core)](../../adr/ADR_INDEX.md).
- Status counts are tracked in the status metrics block above.

---

## Technical Architecture

### Module structure (core runtime)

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

### High-level dependency sketch (non-exhaustive)

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 22, "rankSpacing": 26, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  exceptions["exceptions"] --> result["result"]
  result --> runtime["runtime"]
  runtime --> injector["injector"]
  registry["registry"] --> injector
  scope["scope"] --> injector
  hooks["hooks"] --> injector
  dep_graph["graph"] --> injector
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

### Gates and checks

- RUN-01: policy gates (SSOT + docs + tooling)
- RUN-90: mypy
- RUN-91: ruff lint
- RUN-92: ruff format
- RUN-94: coverage

See [Runbook Registry](../../guides/reference/05_RUNBOOK_REGISTRY.md) for details.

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

- Active milestones and owners live in [Planning Directory](../../planning/README.md).
- Release status and notes live in [Release Hub](../../../release/README.md) and
  [Changelog](../../../release/CHANGELOG.md).
- Doc freshness and review obligations live in [00 Documentation Audit](00_DOC_AUDIT.md).

---

## Appendix

Historical change logs and prior fix notes are maintained in release notes and ADR history.
