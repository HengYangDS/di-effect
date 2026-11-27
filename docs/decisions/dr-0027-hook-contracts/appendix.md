---
subject: di-effect:decision:dr-0027:appendix
role: explanation
state: canonical
relations:
  part_of: ../dr-0027-hook-contracts.md
---

# DR-0027 Appendix

This page holds the diagrams and sketches of
[DR-0027](../dr-0027-hook-contracts.md). They illustrate the decision and add nothing to it. The
code owns the real interfaces: `HookSpecs` and `HookManager` in
[`hooks/core.py`](../../../packages/di-effect-core/src/di_effect_core/hooks/core.py).

## Decision tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Need extension?]) --> Q1{Core event?}
 Q1 -->|Yes| A1[Use hook taxonomy]
 Q1 -->|No| A2[Keep local cb]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class A1,A2 step
 class Q1 decision
 class Start terminal
```

## Architecture boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 56.0, "padding": 12.0, "rankSpacing": 68.0}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["di-effect-core"]
 direction TB
 Hooks["Hook events"]:::core
 Specs["Hook taxonomy"]:::core
 Hooks --> Specs
 end
 subgraph Plugins["Plugins"]
 direction TB
 Obs["Observability"]:::boundary
 Optional["Optional deps"]:::boundary
 end
 Hooks --> Obs
 Hooks --> Optional
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
```

## Hook specification

Illustrative. This matches `HookSpecs` in the kept module.

```python
from pluggy import HookspecMarker
from di_effect_core.events.envelope import EventEnvelope

hookspec = HookspecMarker("di_effect_core")


class HookSpecs:
    @hookspec
    def on_event(self, event: EventEnvelope) -> None:
        pass

    @hookspec
    def encode(self, obj, obj_type) -> object:
        pass
```

## Emission wrapper

Illustrative. The kept `HookManager.call_hook` catches six exception types rather than every
exception, so an `OSError` from a handler leaves `emit_event`.

```python
def emit_event(pm, event) -> None:
    hook = getattr(pm.hook, "on_event", None)
    if not hook:
        return
    try:
        hook(event=event)
    except Exception:
        return
```
