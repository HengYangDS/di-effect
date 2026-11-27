---
subject: di-effect:decision:dr-0026:appendix
role: explanation
state: canonical
relations:
  part_of: ../dr-0026-serialization-strategy.md
---

# DR-0026 Appendix

This page holds the diagrams and examples of
[DR-0026](../dr-0026-serialization-strategy.md). They illustrate the decision and add nothing to it.
The code owns the real behavior: `safe_encode` and `SafeJSONEncoder` in
[`serde/core.py`](../../../packages/di-effect-core/src/di_effect_core/serde/core.py), and
`safe_encode_with_hooks` in
[`serde/hooks.py`](../../../packages/di-effect-core/src/di_effect_core/serde/hooks.py).

## Decision tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Need serialize]) --> Q1{Need schema?}
 Q1 -->|Yes| A1[Use marsh/pyd]
 Q1 -->|No| Q2{Need fast JSON?}
 Q2 -->|Yes| A2[orjson + safe]
 Q2 -->|No| A3[safe_encode+json]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class A1,A2,A3 step
 class Q1,Q2 decision
 class Start terminal
```

## Architecture boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 U["User code"] --> S["serde.safe_encode"]
 U["User code"] --> SH["safe_encode_hooks"]
 SH --> S
 S --> J["SafeJSONEncoder"]
 SH --> H["pluggy encode hook"]
 H --> A["Optional adapters"]
 A --> O["optional.py"]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class A,H,J,O,S,SH,U step
 class adapters,py,SafeJSONEncoder terminal
```

The kept module is `optional/core.py`, not `optional.py`.

## Safe encode usage

Illustrative only.

```python
import json
from di_effect_core.serde.core import safe_encode

obj = {"error": "Missing dependency", "path": ["UserService", "Database"]}
payload = safe_encode(obj)
data = json.dumps(payload, sort_keys=True)
```

Notes:

- `safe_encode` is built not to raise for the value kinds it knows. A probe showed it can still
  raise from an object whose own representation raises.
- Deterministic output is enforced by sorted keys at the JSON boundary, and it holds for the value
  kinds the encoder knows. An object without a custom representation encodes to a default form that
  carries a memory address.

## Optional adapter

Illustrative.

```python
from typing import Any
from di_effect_core.hooks.core import hookimpl
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available


@hookimpl
def encode(obj: Any, obj_type: Any) -> Any:
    orjson = optional("orjson")
    if not optional_available(orjson):
        return None
    try:
        return orjson.dumps(obj).decode("utf-8")
    except Exception:
        return None
```

Notes:

- orjson is an optional performance dependency.
- An adapter returns None to defer when it does not support the object.
- `safe_encode_with_hooks` invokes the hook-based encoders.
- No kept module implements this adapter today. The `orjson` extra of the core manifest declares the
  dependency and nothing imports it.
