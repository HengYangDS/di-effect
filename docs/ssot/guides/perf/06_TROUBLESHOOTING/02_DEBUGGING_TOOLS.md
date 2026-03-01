# Debugging Tools

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Performance Troubleshooting Guide](../06_TROUBLESHOOTING.md)

## Enable Debug Logging

```python
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger("di_effect")
logger.setLevel(logging.DEBUG)

# Now resolution will log detailed info
service = injector.resolve(MyService)
```

### Metrics Aggregation

```python
import logging

from di_effect_core.injector.metrics import MetricsAggregator

logger = logging.getLogger(__name__)

aggregator = MetricsAggregator()

for i in range(100):
    service, metrics = injector.resolve_with_metrics(MyService)
    aggregator.record(metrics)

summary = aggregator.summary()
logger.info("P50: %sms", summary.p50_resolution_time_ms)
logger.info("P95: %sms", summary.p95_resolution_time_ms)
logger.info("P99: %sms", summary.p99_resolution_time_ms)
logger.info("Max: %sms", summary.max_resolution_time_ms)
```

### Profile Resolution

```python
import cProfile
import pstats

pr = cProfile.Profile()
pr.enable()

for _ in range(1000):
    service = injector.resolve(MyService)

pr.disable()

stats = pstats.Stats(pr)
stats.sort_stats("cumulative")
stats.print_stats(20)  # Top 20 functions
```

### Memory Profiling

```python
from memory_profiler import profile


@profile
def resolve_many():
    for _ in range(1000):
        service = injector.resolve(MyService)


resolve_many()
```
