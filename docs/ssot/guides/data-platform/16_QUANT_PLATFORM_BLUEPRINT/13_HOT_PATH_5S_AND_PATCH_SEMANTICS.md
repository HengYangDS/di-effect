# Hot Path (5s) and Patch Semantics

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Keep L1 under 5s without sacrificing correctness.

Hot path:

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  Ingest["Ingest"] --> Normalize["Normalize"] --> Dedupe["Dedupe"] --> Window["Stream window"] --> Base["Minute base v0"] --> Publish["Publish"] --> Patch["Patch v1+"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Ingest,Normalize,Dedupe,Window,Base,Publish,Patch step
```

Rules:

- v0 minute bars are published within 5s of the minute end.
- Late events are written to patch tables with monotonic patch_version.
- Consumers read base + latest patch; L3 finalizes PIT correctness.
- Watermarks are externalized and controlled by SLA policy.

Reference details: [Data Platform - Streaming and Real-time](../09_STREAMING_REALTIME.md).
