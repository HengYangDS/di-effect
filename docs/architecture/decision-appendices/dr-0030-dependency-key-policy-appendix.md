---
subject: di-effect:decision:dr-0030:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0030-dependency-key-policy.md
---

# DR-0030 Appendix

This page holds the boundary diagram of [DR-0030](../../decisions/dr-0030-dependency-key-policy.md). It
illustrates the decision and adds nothing to it. The code owns the real types:
[`keys/core.py`](../../../packages/di-effect-core/src/di_effect_core/keys/core.py).

## Architecture boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 72.0, "padding": 14.0, "rankSpacing": 88.0}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 DepKey["DepKey"]:::core
 TypeKey["TypeKey"]:::core
 NameKey["NameKey"]:::core
 DepKey --> TypeKey
 DepKey --> NameKey
 end
 subgraph Runtime["Runtime"]
 direction TB
 Registry["Registry"]:::boundary
 Graph["DependencyGraph"]:::boundary
 Injector["Injector"]:::boundary
 end
 DepKey --> Registry
 DepKey --> Graph
 DepKey --> Injector
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
```
