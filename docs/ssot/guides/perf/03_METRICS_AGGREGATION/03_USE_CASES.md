# Use Cases

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../03_METRICS_AGGREGATION.md](../03_METRICS_AGGREGATION.md)

### 1. Batch Resolution Monitoring

Monitor performance when resolving multiple dependencies at startup:

```python
from di_effect_core.injector.metrics import MetricsAggregator


def initialize_services(injector, service_types):
    """Initialize services with performance monitoring."""
    aggregator = MetricsAggregator()
    instances = []

    for service_type in service_types:
        instance, metrics = injector.resolve_with_metrics(service_type)
        aggregator.record(metrics)
        instances.append(instance)

    summary = aggregator.summary()

    # Log startup performance
    log.info(
        f"Initialized {summary.total_operations} services in "
        f"{summary.total_resolution_time_ms:.2f}ms "
        f"(P99: {summary.p99_resolution_time_ms:.2f}ms)"
    )

    return instances, summary
```

### 2. Performance Regression Detection

Compare metrics across application versions:

```python
def run_performance_benchmark(injector, service_types):
    """Run performance benchmark and detect regressions."""
    aggregator = MetricsAggregator()

    for service_type in service_types:
        instance, metrics = injector.resolve_with_metrics(service_type)
        aggregator.record(metrics)

    summary = aggregator.summary()

    # Check against baseline (e.g., from previous version)
    BASELINE_P99_MS = 10.0
    if summary.p99_resolution_time_ms > BASELINE_P99_MS * 1.2:
        raise AssertionError(
            f"Performance regression detected: "
            f"P99 latency {summary.p99_resolution_time_ms:.2f}ms "
            f"exceeds baseline {BASELINE_P99_MS}ms by >20%"
        )

    return summary
```

### 3. Production Health Monitoring

Track resolution metrics in production to identify issues:

```python
import logging

logger = logging.getLogger(__name__)


def monitor_resolution_health(aggregator, injector):
    """Alert on unhealthy resolution patterns."""
    summary = aggregator.summary()

    # Check P99 latency
    if summary.p99_resolution_time_ms > 100.0:
        logger.warning(
            f"High P99 resolution latency: {summary.p99_resolution_time_ms:.2f}ms"
        )

    # Check cache hit rate
    if summary.avg_cache_hit_rate < 0.8:
        logger.warning(
            f"Low cache hit rate: {summary.avg_cache_hit_rate:.1%} " f"(expected >80%)"
        )

    # Check depth utilization
    if config.limits.max_resolution_depth:
        depth_utilization = summary.max_stack_depth / config.limits.max_resolution_depth
        if depth_utilization > 0.8:
            logger.warning(
                f"Resolution depth at {depth_utilization:.1%} of limit "
                f"({summary.max_stack_depth}/{config.limits.max_resolution_depth})"
            )

    # Check cache pressure
    if summary.max_cache_pressure > 0.8:
        logger.warning(f"Cache pressure at {summary.max_cache_pressure:.1%} of limit")
```

### 4. Request-Scoped Metrics

Aggregate metrics within a request scope:

```python
from contextvars import ContextVar
from di_effect_core.injector.metrics import MetricsAggregator

# Thread-local aggregator for request scope
_request_aggregator: ContextVar[MetricsAggregator] = ContextVar(
    "_request_aggregator", default=None
)


def start_request_metrics():
    """Initialize metrics aggregator for request."""
    aggregator = MetricsAggregator()
    _request_aggregator.set(aggregator)
    return aggregator


def record_request_metric(metrics):
    """Record metrics in current request scope."""
    aggregator = _request_aggregator.get()
    if aggregator:
        aggregator.record(metrics)


def end_request_metrics():
    """Finalize request metrics and log summary."""
    aggregator = _request_aggregator.get()
    if not aggregator or aggregator.count() == 0:
        return None

    summary = aggregator.summary()
    log.info(
        f"Request resolved {summary.total_operations} dependencies in "
        f"{summary.total_resolution_time_ms:.2f}ms "
        f"(cache hit rate: {summary.avg_cache_hit_rate:.1%})"
    )

    _request_aggregator.set(None)
    return summary


# Usage in HTTP handler
def handle_request(request):
    start_request_metrics()
    try:
        # Process request (resolutions recorded automatically)
        result = process(request)
        return result
    finally:
        end_request_metrics()
```

---
