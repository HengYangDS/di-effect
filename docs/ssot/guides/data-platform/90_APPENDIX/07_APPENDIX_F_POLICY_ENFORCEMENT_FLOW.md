# Appendix F: Policy Enforcement Flow

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../90_APPENDIX.md](../90_APPENDIX.md)

> **Goal**: Show where quality, schema, and governance checks run.

Key takeaways:

- Governance runs before execution.
- Quality runs after execution by default.

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 30, "rankSpacing": 36, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Build["Build Phase"]
 direction LR
 P1["Validate Metadata"]
 P2["Attach Policies"]
 end
 subgraph Run["Run Phase"]
 direction LR
 R1["Resolve Deps"]
 R2["Apply Governance"]
 R3["Run Step"]
 R4["Run Quality Checks"]
 R5["Emit Lineage"]
 end

 P1 --> P2 --> R1 --> R2 --> R3 --> R4 --> R5

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 class P1,P2,R1,R2,R3,R4,R5 step
```

Notes:

- Governance runs before step execution to avoid PII exposure.
- Quality checks may run after execution and write audit artifacts.

---
