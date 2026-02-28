# Quick Start

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../03_METRICS_AGGREGATION.md](../03_METRICS_AGGREGATION.md)

### Basic Usage

```python
import logging

from di_effect_core.injector.metrics import MetricsAggregator

logging.basicConfig(level="INFO", format="%(message)s")
logger = logging.getLogger(__name__)

# Initialize aggregator
aggregator = MetricsAggregator()

# Resolve multiple services and collect metrics
services = [UserService, OrderService, PaymentService, NotificationService]
for service_type in services:
    instance, metrics = injector.resolve_with_metrics(service_type)
    aggregator.record(metrics)

# Get aggregated statistics
summary = aggregator.summary()

logger.info("Total operations: %s", summary.total_operations)
logger.info("Average latency: %.2fms", summary.avg_resolution_time_ms)
logger.info("P99 latency: %.2fms", summary.p99_resolution_time_ms)
logger.info("Cache hit rate: %.1f%%", summary.avg_cache_hit_rate * 100)
```

---
