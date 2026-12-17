---
subject: di-effect:decision:dr-0001:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0001-immutability.md
---

# DR-0001 Appendix

This page holds the selection diagram, the architecture boundary diagram and the retention notes of
[DR-0001](../../decisions/dr-0001-immutability.md). They illustrate the decision and add nothing to it. The code
owns the real structures: `Registry` in
[`registry/core.py`](../../../packages/di-effect-core/src/di_effect_core/registry/core.py), the
retention bounds in
[`registry/versions.py`](../../../packages/di-effect-core/src/di_effect_core/registry/versions.py)
and the map abstraction in
[`runtime/maps/backend.py`](../../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py).

## Selection

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Component review]) --> Runtime{Runtime store?}
 Runtime -->|No| HotPath{Hot path? profiled}
 HotPath -->|No| Complex{Deep immutability?}
 Complex -->|No| Simple{Small value 5max}
 Simple -->|No| ReEval["Re-evaluate"]
 Runtime -->|Yes| MapBackendLock[MapBackend + Lock]
 HotPath -->|Yes| MapBackend[MapBackend auto]
 Complex -->|Yes| Pyrsistent[pyrsistent]
 Simple -->|Yes| Attrs[attrs.frozen]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class Attrs,MapBackend,MapBackendLock,Pyrsistent,ReEval step
 class Complex,HotPath,Runtime,Simple decision
 class Start terminal
```

The derivation from the invariants follows: a runtime store takes `MapBackend` with a lock, a
profiled hot-path map takes `MapBackend` with the fast path preferred and a fallback on failure,
deep immutability takes `pyrsistent`, and a simple value object takes `attrs.frozen`. "Hot path"
means the profiling gate, not guesswork.

## Architecture boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Registry["Registry backend"]:::core
 Graph["Graph map_backend/pset"]:::core
 Plan["Plan tuple"]:::core
 Scope["Scope shell, frozen ScopeContext"]:::runtime
 Registry --- Graph --- Plan --- Scope
 end
 subgraph Boundary["Boundary"]
 direction TB
 Effect["Effect (R,E,T)"]:::boundary
 Computation["Computation immut"]:::boundary
 Effect --- Computation
 end
 subgraph User["User"]
 direction TB
 Strategy["StrategyState dict"]:::user
 Factor["FactorData NumPy"]:::user
 Plugin["Plugin structure"]:::user
 Strategy --- Factor --- Plugin
 end
 Core --> Boundary --> User
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
 classDef runtime fill:#fff7ed,stroke:#f97316,stroke-width:2px,color:#7c2d12
 style Core fill:#f8fafc,stroke:#e2e8f0,stroke-width:1px,color:#0f172a
 style Boundary fill:#f5f3ff,stroke:#e9d5ff,stroke-width:1px,color:#0f172a
 style User fill:#f8fafc,stroke:#e2e8f0,stroke-width:1px,color:#0f172a
```

## Version retention and scope binding

The enterprise default for versioned core structures:

- A versioned core structure carries a monotonically increasing version number.
- The default retention window keeps the current and the previous version, so a rollback stays
  possible without unbounded growth.
- For canary and hot updates, the window can be widened through `RetentionPolicy`
  (`max_generations`, `ttl_seconds`), and a retired version is released explicitly.
- An old version is released when no active scope references it; after release, garbage collection
  should leave at most one retained version.
- A scope binds to a registry version. Switching versions requires a new scope or an explicit reset,
  so mixed-version instances cannot arise.

The repository code that carries this today is `Registry` (retained window and release) and
`ScopeContext.bind_version` in
[`scope/context.py`](../../../packages/di-effect-core/src/di_effect_core/scope/context.py), which
refuses a context bound to a different registry version.

## ExecutionPlan canonicalization contract

- The compiler normalizes unordered inputs, maps and sets, into stable ordered representations such
  as sorted tuples.
- Code does not rely on incidental dict insertion order for cross-runtime stability.
- Tokens are hashable and deterministic: no mutable object and no process-randomized identifier.
- Property tests verify canonicalization across backends and Python versions.
