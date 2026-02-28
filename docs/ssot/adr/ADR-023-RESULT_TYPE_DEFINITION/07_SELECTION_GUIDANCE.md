# Selection Guidance

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../ADR-023-RESULT_TYPE_DEFINITION.md](../ADR-023-RESULT_TYPE_DEFINITION.md)

### Decision Tree

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

### Derivation Steps - From Invariants to Design

1. Sum type invariant -> explicit Success and Failure branches only.
2. Explicit boundary invariant -> no implicit capture in core combinators.
3. Observability requirement -> immutable metadata and safe log encoding.
4. Closure invariant -> closed hierarchy with explicit constructors.
5. Enterprise safety -> metadata-aware equality and audit-safe logging defaults.

---
