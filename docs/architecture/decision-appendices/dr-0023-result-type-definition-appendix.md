---
subject: di-effect:decision:dr-0023:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0023-result-type-definition.md
---

# DR-0023 Appendix

This page holds the selection tree and the boundary diagram of
[DR-0023](../../decisions/dr-0023-result-type-definition.md). They illustrate the decision and add nothing to it.
The code owns the real types:
[`result/base.py`](../../../packages/di-effect-core/src/di_effect_core/result/base.py) and
[`result/outcomes.py`](../../../packages/di-effect-core/src/di_effect_core/result/outcomes.py).

## Selection tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Use Result]) --> Capture{Capture errors?}
 Capture -->|Yes| Safe[Use Safe API]
 Capture -->|No| Exact[Exact combinators]
 Safe --> Log{Need logs?}
 Exact --> Log
 Log --> Encoder[Use safe encoder]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class Encoder,Exact,Safe step
 class Capture,Log decision
 class Start terminal
```

## Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Result Core"]
 direction TB
 C1["Success/Failure"]:::core
 C2["Core Combinators"]:::core
 C1 --- C2
 end
 subgraph Boundary["Boundary Layer"]
 direction TB
 B1["Safe API"]:::boundary
 B2["Safe Log Encoder"]:::boundary
 B1 --- B2
 end
 subgraph User["User Layer"]
 direction TB
 U1["Domain Errors"]:::user
 U2["App Protocols"]:::user
 U1 --- U2
 end
 Core --> Boundary --> User
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
 style Core fill:#f8fafc,stroke:#e2e8f0,stroke-width:1px,color:#0f172a
 style Boundary fill:#f5f3ff,stroke:#e9d5ff,stroke-width:1px,color:#0f172a
 style User fill:#f8fafc,stroke:#e2e8f0,stroke-width:1px,color:#0f172a
```
