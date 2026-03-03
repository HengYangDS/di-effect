# Contract Change Flow - Approval -> Canary -> Rollback

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Provide a safe path for schema evolution.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 30, "padding": 4, "rankSpacing": 36}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Owner["Owner"]
 direction LR
 A["Propose Schema"]
 E["Revise Change"]
 end
 subgraph Platform["Platform/CI"]
 direction LR
 B["Shadow Validate"]
 C{Compat Check}
 end
 subgraph Runtime["Runtime"]
 direction LR
 D["Canary Run"]
 F["Monitor Signals"]
 G{Stable}
 H["Promote Release"]
 I["Rollback Version"]
 end

 A --> B --> C
 C -->|Pass| D
 C -->|Fail| E
 E --> A
 D --> F --> G
 G -->|Yes| H
 G -->|No| I

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 class A,B,D,F,H,I,E step
 class C,G decision
```

Notes:

- Canary uses a bounded window and pinned `release.version`.
- Rollback re-pins to prior `schema.version` and the script registry hash (`script.hash`).
