---
subject: di-effect:decision:dr-0021:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0021-config-dsl-syntax-sugar.md
---

# DR-0021 Appendix

This page holds the boundary diagram of [DR-0021](../../decisions/dr-0021-config-dsl-syntax-sugar.md). It
illustrates the decision and adds nothing to it. The code owns the real behavior: the loaders in
[`loaders/dispatch.py`](../../../packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/dispatch.py)
and the adapter in
[`config/base.py`](../../../packages/di-effect-stdlib/src/di_effect_stdlib/config/base.py).

## Architecture boundary

The core parses no config file and validates no config schema. The stdlib's
[`casting/parse.py`](../../../packages/di-effect-stdlib/src/di_effect_stdlib/casting/parse.py) holds
small string helpers, among them `parse_json_safe` and `parse_list_from_str`, which the stdlib
adapters call. The file loaders and the adapter live in `di_effect_stdlib.config`, and an
application passes the typed object to the injector as an ordinary Python value.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["di-effect-core"]
 direction TB
 Injector["Injector"]:::core
 end
 subgraph Config["Config (di_effect_stdlib.config)"]
 direction TB
 Parser["Config parser"]:::boundary
 Validator["Validator"]:::boundary
 Adapter["Config adapter"]:::boundary
 Parser --> Validator --> Adapter
 end
 Adapter --> Injector
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
```
