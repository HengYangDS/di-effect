# Getting Help

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Performance Troubleshooting Guide](../06_TROUBLESHOOTING.md)

## Gather Information

```python
# Run diagnostics
from di_effect_core.injector.core import Injector

snapshot = injector.diagnostics()
print(snapshot)
```

### Share Metrics

```python
import logging

logger = logging.getLogger(__name__)

service, metrics = injector.resolve_with_metrics(MyService)
logger.info("Metrics: %s", metrics)
```

### Create Minimal Reproducer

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
