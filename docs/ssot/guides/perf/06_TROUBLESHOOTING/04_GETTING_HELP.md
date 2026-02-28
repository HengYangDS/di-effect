# Getting Help

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../06_TROUBLESHOOTING.md](../06_TROUBLESHOOTING.md)

### 1. Gather Information

```python
# Run diagnostics
from di_effect_core.injector.core import Injector

snapshot = injector.diagnostics()
print(snapshot)
```

### 2. Share Metrics

```python
import logging

logger = logging.getLogger(__name__)

service, metrics = injector.resolve_with_metrics(MyService)
logger.info("Metrics: %s", metrics)
```

### 3. Create Minimal Reproducer

```python
# Minimal example that reproduces issue
from di_effect_core.injector.core import Injector
import attrs


@attrs.define
class SlowService:
    # ... minimal code to reproduce
    pass


injector = Injector()
injector.register(SlowService, SlowService)

# This is slow (include timing)
service = injector.resolve(SlowService)
```

---
