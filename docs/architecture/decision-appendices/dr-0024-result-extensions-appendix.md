---
subject: di-effect:decision:dr-0024:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0024-result-extensions.md
---

# DR-0024 Appendix

This page holds the selection tree and the boundary diagram of
[DR-0024](../../decisions/dr-0024-result-extensions.md). They illustrate the decision and add nothing to it. The
code owns the real helpers:
[`result/combinators.py`](../../../packages/di-effect-core/src/di_effect_core/result/combinators.py)
and
[`result/inspectors.py`](../../../packages/di-effect-core/src/di_effect_core/result/inspectors.py).

## Selection tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Need Result help]) --> Q1{Core semantics?}
 Q1 -->|Yes| Core[Use DR-0023 API]
 Q1 -->|No| Q2{New semantics?}
 Q2 -->|Yes| Reject["No add; new DR"]
 Q2 -->|No| Ext[Add to extensions]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class Core,Ext,Reject step
 class Q1,Q2 decision
 class Start terminal
```

## Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Result Core"]
 direction TB
 C1["Success/Failure"]:::core
 C2["Core combinators"]:::core
 C1 --- C2
 end
 subgraph Ext["Extensions"]
 direction TB
 E1["map_or / map_orE"]:::boundary
 E2["apply/zip/swap/ins"]:::boundary
 E1 --- E2
 end
 subgraph User["User layer"]
 direction TB
 U1["Domain code"]:::user
 U2["Adapters"]:::user
 U1 --- U2
 end
 Core --> Ext --> User
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
 style Core fill:#f8fafc,stroke:#e2e8f0,stroke-width:1px,color:#0f172a
 style Ext fill:#f5f3ff,stroke:#e9d5ff,stroke-width:1px,color:#0f172a
 style User fill:#f8fafc,stroke:#e2e8f0,stroke-width:1px,color:#0f172a
```
