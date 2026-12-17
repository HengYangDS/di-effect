---
subject: di-effect:decision:dr-0033:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0033-dependency-cycle-policy.md
---

# DR-0033 Appendix

This page holds the boundary diagram of [DR-0033](../../decisions/dr-0033-dependency-cycle-policy.md). It
illustrates the decision and adds nothing to it. The code owns the real detection:
[`graph/core.py`](../../../packages/di-effect-core/src/di_effect_core/graph/core.py) and
[`graph/kernel/graph.py`](../../../packages/di-effect-core/src/di_effect_core/graph/kernel/graph.py).

## Architecture boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Graph["DependencyGraph"]:::core
 Detector["Cycle detector"]:::core
 Guard["Lazy guard"]:::core
 Graph --> Detector
 Graph --> Guard
 end
 subgraph User["User layer"]
 direction TB
 Providers["Providers"]:::user
 LazyDependencies["Lazy dependencies"]:::user
 end
 Providers --> Graph
 LazyDependencies --> Guard
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```
