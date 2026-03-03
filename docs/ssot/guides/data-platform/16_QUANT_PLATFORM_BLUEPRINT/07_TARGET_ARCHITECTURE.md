# Target Architecture

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Provide a concrete target for the centralized platform.

Layered view:

| Layer | SLA        | Scope                | Examples                      | Notes            |
| ----- | ---------- | -------------------- | ----------------------------- | ---------------- |
| L0    | sub-second | colo proximity       | raw feed, order book          | separate system  |
| L1    | \<= 5s     | centralized hot path | tick, quote, snapshot, minute | strict SLA       |
| L2    | 1-5 min    | intraday enrich      | news, analyst, supply chain   | patch L1 if late |
| L3    | T+0/T+1    | batch and audit      | fundamentals, corp actions    | PIT final        |

High-level flow:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 24, "padding": 4, "rankSpacing": 28}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  Sources["Sources"] --> Landing["Landing"] --> ODS["ODS (PIT)"] --> Curated["Curated"] --> Serving["Serving"] --> Exports["Exports"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Sources,Landing,ODS,Curated,Serving,Exports step
```

L1 is fast and minimal. L2/L3 enforce full quality and finalize PIT.
