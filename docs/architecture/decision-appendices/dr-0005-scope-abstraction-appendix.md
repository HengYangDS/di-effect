---
subject: di-effect:decision:dr-0005:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0005-scope-abstraction.md
---

# DR-0005 Appendix

This page holds the boundary diagram of [DR-0005](../../decisions/dr-0005-scope-abstraction.md). It illustrates
the decision and adds nothing to it. The code owns the real lifecycle: `ScopeManager` in
[`scope/manager.py`](../../../packages/di-effect-core/src/di_effect_core/scope/manager.py) and
`ScopeContext` in
[`scope/context.py`](../../../packages/di-effect-core/src/di_effect_core/scope/context.py).

## Architecture boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 ScopeManager["ScopeManager"]:::core
 MapStore["MapBackend store"]:::core
 Context["contextvars"]:::core
 ScopeManager --> MapStore
 ScopeManager --> Context
 end
 subgraph User["User layer"]
 direction TB
 Business["Business objects"]:::user
 Requests["Request handlers"]:::user
 end
 Requests --> ScopeManager
 ScopeManager --> Business
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```
