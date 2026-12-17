---
subject: di-effect:decision:dr-0006:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0006-constructor-injection.md
---

# DR-0006 Appendix

This page holds the boundary diagram of [DR-0006](../../decisions/dr-0006-constructor-injection.md). It
illustrates the decision and adds nothing to it. The code owns the real path: `Injector` in
[`injector/variants/core.py`](../../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py)
and the parameter collector in
[`injector/resolve_ops/factory.py`](../../../packages/di-effect-core/src/di_effect_core/injector/resolve_ops/factory.py).

## Architecture boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Registry["Registry"]:::core
 Injector["Injector"]:::core
 Providers["Providers"]:::core
 Registry --> Injector
 Providers --> Injector
 end
 subgraph User["User layer"]
 direction TB
 Ctor["User constructors"]:::user
 Factories["Factories"]:::user
 end
 Ctor --> Providers
 Factories --> Providers
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```
