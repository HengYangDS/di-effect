---
subject: di-effect:decision:dr-0031:appendix
role: explanation
state: canonical
relations:
  part_of: ../dr-0031-field-capability-absorption.md
---

# DR-0031 Appendix

This page holds the architecture boundary diagram and the migration mapping of
[DR-0031](../dr-0031-field-capability-absorption.md). They illustrate the decision and add nothing
to it. The code owns the real surfaces: `Registry` in
[`registry/core.py`](../../../packages/di-effect-core/src/di_effect_core/registry/core.py),
`DependencyGraph` in
[`graph/core.py`](../../../packages/di-effect-core/src/di_effect_core/graph/core.py), `Injector` in
[`injector/variants/core.py`](../../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py)
and the key types in
[`keys/core.py`](../../../packages/di-effect-core/src/di_effect_core/keys/core.py).

## Architecture boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 56.0, "padding": 12.0, "rankSpacing": 68.0}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Registry["Registry"]:::core
 Graph["DependencyGraph"]:::core
 Injector["Injector"]:::core
 Keys["Dep/Name/Type key"]:::core
 Registry --> Graph
 Graph --> Injector
 Keys --> Registry
 Keys --> Graph
 Keys --> Injector
 end
 subgraph Extensions["Extensions"]
 direction TB
 Prior["Prior adapters"]:::boundary
 end
 Prior --> Registry
 Prior --> Injector
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
```

## Migration mapping

Illustrative only.

| Prior name  | Core replacement                      |
| ----------- | ------------------------------------- |
| Field       | Registry + DependencyGraph + Injector |
| Particle    | Registry.register(...) with DepKey    |
| entangle    | DependencyGraph.add_edge(...)         |
| observe     | Injector.resolve(...)                 |
| observe_all | Injector.run(...)                     |

Notes:

- Mapping is conceptual; no facade types exist in core.
- Any prior naming convenience belongs in extensions.

The first note is the record's own wording. The record's evidence names `DiContext` in
[`runtime/di.py`](../../../packages/di-effect-core/src/di_effect_core/runtime/di.py), a facade type
over `Injector` that the core holds today.
