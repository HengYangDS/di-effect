# 11.15 Hook Pack - Single Registration

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**:
  [../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)

- **Example ID**: `APP-HOOK-PACK-001`

- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.15

```python
from typing import List, Any
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.hooks.core import hookimpl, get_global_hooks

events: List[str] = []


class ObservabilityPack:
    @hookimpl
    def on_event(self, event: EventEnvelope) -> Any:
        dep_name = event.payload.get("dependency")
        if event.name == "di.resolve.start":
            events.append(f"resolve_start:{dep_name}")
        elif event.name == "di.resolve.error":
            events.append(f"resolve_error:{dep_name}")


get_global_hooks().register(ObservabilityPack())
```
