# Migration Runbook Flow - Cutover/Rollback

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Make cutover reversible with explicit gates.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 30, "padding": 4, "rankSpacing": 36}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Plan["Plan/Prep"]
 direction LR
 A["Plan Diff"]
 B["Baseline Snapshot"]
 end
 subgraph Validate["Validate"]
 direction LR
 C["Dual Run Window"]
 D["Compare Checksums"]
 E{Gate Pass}
 K["Fix Config"]
 end
 subgraph Cutover["Cutover"]
 direction LR
 F["Cutover Release"]
 end
 subgraph Observe["Observe"]
 direction LR
 G["Monitor SLO"]
 H{Stable}
 I["Finalize Cleanup"]
 J["Rollback Release"]
 end

 A --> B --> C --> D --> E
 E -->|Yes| F --> G --> H
 E -->|No| K --> C
 H -->|Yes| I
 H -->|No| J

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 class A,B,C,D,F,G,I,J,K step
 class E,H decision
```

Parity checks:

- Dataset counts and checksums match.
- `quality.pass` matches by window.
- Lineage edges stable after cutover.
- Alert volume does not increase.

Data residency rules:

- Keep data in-region when required.
- Enforce `source.uri`/`sink.uri` locality.
- Audit cross-region transfers.
