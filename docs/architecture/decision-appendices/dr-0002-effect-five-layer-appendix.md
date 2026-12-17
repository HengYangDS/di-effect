---
subject: di-effect:decision:dr-0002:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0002-effect-five-layer.md
---

# DR-0002 Appendix

This page holds the layer selection tree and the layer boundary diagram of
[DR-0002](../../decisions/dr-0002-effect-five-layer.md). They illustrate the decision and add nothing to it. The
code owns the real layer map: `Effect` in
[`effect/core.py`](../../../packages/di-effect-core/src/di_effect_core/effect/core.py),
`Computation` in
[`computation/core.py`](../../../packages/di-effect-core/src/di_effect_core/computation/core.py) and
`Injector` in
[`injector/variants/core.py`](../../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py).

## Selection tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Need assessment]) --> Q1{Need error/value?}
 Q1 -->|Yes| L0[Layer 0: Result]
 Q1 -->|No| Q2{Need composition?}
 Q2 -->|Yes| L1[Layer 1: Effect]
 Q2 -->|No| Q3{Need dependencies?}
 Q3 -->|Yes| L2[Layer 2: Comp]
 Q3 -->|No| Q4{Need lifecycle?}
 Q4 -->|Yes| L3[Layer 3: Deps]
 Q4 -->|No| L4[Layer 4: Injector]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class L0,L1,L2,L3,L4 step
 class Q1,Q2,Q3,Q4 decision
 class Start terminal
```

## Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 L0["Layer 0: Result"]:::core
 L1["Layer 1: Effect"]:::core
 L2["Layer 2: Comp"]:::core
 L0 --> L1 --> L2
 end
 subgraph Runtime["Runtime layers"]
 direction TB
 L3["Layer 3: Deps"]:::boundary
 L4["Layer 4: Injector"]:::boundary
 L3 --> L4
 end
 subgraph User["User layer"]
 direction TB
 U1["Business logic"]:::user
 U2["Plugins"]:::user
 end
 Core --> Runtime --> User
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```
