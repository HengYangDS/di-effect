# Selection Guidance

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../ADR-001-IMMUTABILITY.md](../ADR-001-IMMUTABILITY.md)

### Decision Tree

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Component review]) --> Runtime{Runtime store?}
 Runtime -->|No| HotPath{Hot path? profiled}
 HotPath -->|No| Complex{Deep immutability?}
 Complex -->|No| Simple{Small value 5max}
 Simple -->|No| ReEval["Re-evaluate"]
 Runtime -->|Yes| MapBackendLock[MapBackend + Lock]
 HotPath -->|Yes| MapBackend[MapBackend auto]
 Complex -->|Yes| Pyrsistent[pyrsistent]
 Simple -->|Yes| Attrs[attrs.frozen]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class Attrs,MapBackend,MapBackendLock,Pyrsistent,ReEval step
 class Complex,HotPath,Runtime,Simple decision
 class Start terminal
```

### Derivation Steps - From Invariants to Design

**Note**: "Hot path" refers to the profiling gate in guidelines (profiled, high-frequency maps; no
guesswork).

1. **Runtime store** -> `MapBackend + Lock` (auto prefers fast path, falls back on failure)
2. **Hot path map** -> `MapBackend` (auto prefers fast path, falls back on failure)
3. **Deep immutability** -> `pyrsistent`
4. **Simple value object** -> `di_effect_compat.attrs.frozen`

---
