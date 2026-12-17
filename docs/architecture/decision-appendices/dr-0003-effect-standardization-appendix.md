---
subject: di-effect:decision:dr-0003:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0003-effect-standardization.md
---

# DR-0003 Appendix

This page holds the boundary diagram of [DR-0003](../../decisions/dr-0003-effect-standardization.md). It
illustrates the decision and adds nothing to it. The code owns the real types: `Result` in
[`result/base.py`](../../../packages/di-effect-core/src/di_effect_core/result/base.py), `Effect` in
[`effect/core.py`](../../../packages/di-effect-core/src/di_effect_core/effect/core.py) and
`Computation` in
[`computation/core.py`](../../../packages/di-effect-core/src/di_effect_core/computation/core.py).

## Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core type set"]
 direction TB
 R["Result[E, T]"]:::core
 E["Effect[R, E, T]"]:::core
 C["Computation[R,E,T]"]:::core
 R --> E --> C
 end
 subgraph User["User"]
 direction TB
 U1["Domain-specific effects"]:::user
 U2["Domain effects"]:::user
 end
 Core --> User
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```
