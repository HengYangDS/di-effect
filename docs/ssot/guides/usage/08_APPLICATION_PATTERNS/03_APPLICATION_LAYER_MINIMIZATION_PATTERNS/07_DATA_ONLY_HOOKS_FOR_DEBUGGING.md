# 11.7 Data-Only Hooks for Debugging

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**:
  [../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)

- **Example ID**: `APP-HOOKS-001`

- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.6

```python
from typing import List, Any
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.hooks.core import hookimpl, get_global_hooks

events: List[str] = []


class DebugHooks:
    @hookimpl
    def on_event(self, event: EventEnvelope) -> Any:
        if event.name != "di.resolve.error":
            return
        events.append(f"resolve_error:{event.payload.get('dependency')}")


global_hooks = get_global_hooks()
global_hooks.register(DebugHooks())
```
