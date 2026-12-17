---
subject: di-effect:decision:dr-0011:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0011-observability-strategy.md
---

# DR-0011 Appendix

This page holds the boundary diagram of [DR-0011](../../decisions/dr-0011-observability-strategy.md). It
illustrates the decision and adds nothing to it. The code owns the real behavior: `HookManager` in
[`hooks/core.py`](../../../packages/di-effect-core/src/di_effect_core/hooks/core.py) and
`safe_encode` in
[`serde/core.py`](../../../packages/di-effect-core/src/di_effect_core/serde/core.py).

## Architecture boundary

The core emits events and does not encode them; a plugin encodes what it receives with the safe
encoder of the core.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["di-effect-core"]
 direction TB
 Hooks["Hook events"]:::core
 Encoder["Safe encoder"]:::core
 end
 subgraph User["User layer"]
 direction TB
 Plugins["Obs plugins"]:::user
 Sinks["Log/metric sinks"]:::user
 end
 Hooks --> Plugins
 Plugins --> Encoder
 Plugins --> Sinks
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```
