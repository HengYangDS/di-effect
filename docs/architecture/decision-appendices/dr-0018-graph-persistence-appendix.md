---
subject: di-effect:decision:dr-0018:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0018-graph-persistence.md
---

# DR-0018 Appendix

This page holds the architecture boundary diagram of [DR-0018](../../decisions/dr-0018-graph-persistence.md). It
illustrates the decision and adds nothing to it. The code owns the real surfaces:
`DependencyGraph.to_mermaid`, `DependencyGraph.to_json` and `DependencyGraph.get_statistics` in
[`graph/core.py`](../../../packages/di-effect-core/src/di_effect_core/graph/core.py), and
`GraphStatistics` in
[`graph/stats.py`](../../../packages/di-effect-core/src/di_effect_core/graph/stats.py).

## Architecture boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core export"]
 direction TB
 G["DependencyGraph"]:::core
 M["to_mermaid"]:::core
 J["to_json"]:::core
 S["get_statistics"]:::core
 G --> M
 G --> J
 G --> S
 end
 subgraph User["User handling"]
 direction TB
 D["Docs"]:::user
 C["CI tools"]:::user
 L["Logs/metrics"]:::user
 end
 M --> D
 J --> C
 S --> L
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```
