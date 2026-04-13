# Metrics Aggregation Guide

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Performance Guides Index](README.md)

## Section Index

This document is split into focused sections:

- [Overview](#overview)
- [Quick Start](#quick-start)
- [Use Cases](#use-cases)
- [API Reference](#api-reference)
- [Percentile Calculation](#percentile-calculation)
- [Best Practices](#best-practices)
- [Testing](#testing)
- [Performance Considerations](#performance-considerations)
- [See Also](#see-also)

For cross-links and navigation, use the section index above.

______________________________________________________________________

## Overview

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Metrics Aggregation Guide](metrics-aggregation.md)

The `MetricsAggregator` provides statistical analysis of resolution metrics across multiple
operations. Use it to monitor batch resolutions, analyze performance patterns, and identify
outliers.

______________________________________________________________________

## Quick Start

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Metrics Aggregation Guide](metrics-aggregation.md)

______________________________________________________________________

## Basic Usage

```python
import logging

from di_effect_core.injector.metrics import MetricsAggregator

logging.basicConfig(level="INFO", format="%(message)s")
logger = logging.getLogger(__name__)

## Initialize aggregator
aggregator = MetricsAggregator()

## Resolve multiple services and collect metrics
services = [UserService, OrderService, PaymentService, NotificationService]
for service_type in services:
    instance, metrics = injector.resolve_with_metrics(service_type)
    aggregator.record(metrics)

## Get aggregated statistics
summary = aggregator.summary()

logger.info("Total operations: %s", summary.total_operations)
logger.info("Average latency: %.2fms", summary.avg_resolution_time_ms)
logger.info("P99 latency: %.2fms", summary.p99_resolution_time_ms)
logger.info("Cache hit rate: %.1f%%", summary.avg_cache_hit_rate * 100)
```

______________________________________________________________________

## Use Cases

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Metrics Aggregation Guide](metrics-aggregation.md)

______________________________________________________________________

## Batch Resolution Monitoring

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

### Performance Regression Detection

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

### Production Health Monitoring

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

### Request-Scoped Metrics

Aggregate metrics within a request scope:

```python
from contextvars import ContextVar
from di_effect_core.injector.metrics import MetricsAggregator

## Thread-local aggregator for request scope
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


## Usage in HTTP handler
def handle_request(request):
    start_request_metrics()
    try:
        # Process request (resolutions recorded automatically)
        result = process(request)
        return result
    finally:
        end_request_metrics()
```

______________________________________________________________________

## API Reference

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Metrics Aggregation Guide](metrics-aggregation.md)

______________________________________________________________________

## MetricsAggregator

### Constructor

```python
aggregator = MetricsAggregator()
```

Initialize a new metrics aggregator.

### Methods

#### `record(metrics: ResolutionMetrics) -> None`

Record metrics from a resolution operation.

```python
instance, metrics = injector.resolve_with_metrics(Service)
aggregator.record(metrics)
```

#### `summary() -> AggregatedMetrics`

Compute aggregated statistics.

**Raises**: `ValueError` if no metrics have been recorded.

```python
summary = aggregator.summary()
summary.total_operations  # 10
summary.p99_resolution_time_ms  # 15.5
```

#### `count() -> int`

Get number of recorded metrics.

```python
aggregator.count()  # 10
```

#### `reset() -> None`

Clear all recorded metrics.

```python
aggregator.reset()
aggregator.count()  # 0
```

### AggregatedMetrics

Immutable dataclass containing aggregated statistics.

#### Attributes

| Attribute                     | Type            | Description                                 |
| ----------------------------- | --------------- | ------------------------------------------- |
| `total_operations`            | `int`           | Total number of resolution operations       |
| `total_resolution_time_ms`    | `float`         | Sum of all resolution times                 |
| `total_cache_hits`            | `int`           | Sum of all cache hits                       |
| `total_cache_misses`          | `int`           | Sum of all cache misses                     |
| `total_dependencies_resolved` | `int`           | Sum of all dependencies resolved            |
| `total_compilation_time_ms`   | `float`         | Sum of all compilation times                |
| `max_stack_depth`             | `int`           | Maximum stack depth observed                |
| `max_graph_size`              | `int`           | Maximum graph size observed                 |
| `max_cache_pressure`          | `float`         | Maximum cache pressure observed (0.0-1.0)   |
| `max_singleton_count`         | `int`           | Maximum singleton cache size observed       |
| `max_singletons_limit`        | `int` or `None` | Maximum configured singleton limit observed |
| `avg_resolution_time_ms`      | `float`         | Average resolution time per operation       |
| `avg_cache_hit_rate`          | `float`         | Average cache hit rate (0.0-1.0)            |
| `p50_resolution_time_ms`      | `float`         | 50th percentile (median) resolution time    |
| `p95_resolution_time_ms`      | `float`         | 95th percentile resolution time             |
| `p99_resolution_time_ms`      | `float`         | 99th percentile resolution time             |

### Methods (continued)

#### `to_dict() -> dict`

Serialize metrics to dictionary for logging/storage.

```python
summary = aggregator.summary()
data = summary.to_dict()

import json

json.dumps(data, indent=2)
```

Example output:

```json
{
  "total_operations": 100,
  "total_resolution_time_ms": 523.5,
  "total_cache_hits": 85,
  "total_cache_misses": 15,
  "total_dependencies_resolved": 100,
  "total_compilation_time_ms": 42.3,
  "max_stack_depth": 12,
  "max_graph_size": 1523,
  "max_cache_pressure": 0.34,
  "max_singleton_count": 950,
  "max_singletons_limit": 10000,
  "avg_resolution_time_ms": 5.235,
  "avg_cache_hit_rate": 0.85,
  "p50_resolution_time_ms": 3.2,
  "p95_resolution_time_ms": 12.8,
  "p99_resolution_time_ms": 18.5
}
```

______________________________________________________________________

## Percentile Calculation

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Metrics Aggregation Guide](metrics-aggregation.md)

Percentiles use linear interpolation between closest ranks:

```text
rank = (percentile / 100) * (n - 1)
value = lower + fraction * (upper - lower)
```

______________________________________________________________________

## Example

For values `[1.0, 2.0, 5.0, 10.0, 20.0]`:

- **P50 (median)**: rank = 0.50 * 4 = 2.0 -> `5.0`
- **P95**: rank = 0.95 * 4 = 3.8 -> `10.0 + 0.8 * (20.0 - 10.0)` = `18.0`
- **P99**: rank = 0.99 * 4 = 3.96 -> `10.0 + 0.96 * (20.0 - 10.0)` = `19.6`

______________________________________________________________________

## Best Practices

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Metrics Aggregation Guide](metrics-aggregation.md)

______________________________________________________________________

## Aggregate at Appropriate Scope

Choose aggregation scope based on analysis goals:

```python
## Application startup (one-time)
startup_aggregator = MetricsAggregator()

## Per-request (request-scoped)
request_aggregator = MetricsAggregator()

## Per-minute (time-windowed)
minute_aggregator = MetricsAggregator()
```

### Reset Periodically for Time-Windowed Analysis

```python
import time

aggregator = MetricsAggregator()
last_report = time.time()

while True:
    # Collect metrics
    instance, metrics = injector.resolve_with_metrics(service)
    aggregator.record(metrics)

    # Report every minute
    if time.time() - last_report >= 60:
        if aggregator.count() > 0:
            summary = aggregator.summary()
            log_metrics(summary)
        aggregator.reset()
        last_report = time.time()
```

### Export to Monitoring Systems

Integrate with Prometheus, Datadog, etc.:

```python
from prometheus_client import Histogram, Counter

resolution_time = Histogram(
    "di_resolution_time_seconds",
    "Dependency resolution time",
    buckets=[0.001, 0.005, 0.010, 0.025, 0.050, 0.100],
)

cache_hit_rate = Histogram(
    "di_cache_hit_rate", "Cache hit rate", buckets=[0.0, 0.5, 0.8, 0.9, 0.95, 0.99, 1.0]
)


def export_to_prometheus(summary):
    """Export aggregated metrics to Prometheus."""
    resolution_time.observe(summary.avg_resolution_time_ms / 1000)
    cache_hit_rate.observe(summary.avg_cache_hit_rate)
```

### Alert on Anomalies

Set up automated alerts based on percentiles:

```python
def check_anomalies(summary, baseline):
    """Alert if metrics deviate significantly from baseline."""
    alerts = []

    # P99 latency regression (>50% increase)
    if summary.p99_resolution_time_ms > baseline.p99_resolution_time_ms * 1.5:
        alerts.append(
            f"P99 latency increased {summary.p99_resolution_time_ms / baseline.p99_resolution_time_ms:.1%}"
        )

    # Cache hit rate degradation (>10% drop)
    if summary.avg_cache_hit_rate < baseline.avg_cache_hit_rate - 0.1:
        alerts.append(
            f"Cache hit rate dropped from {baseline.avg_cache_hit_rate:.1%} to {summary.avg_cache_hit_rate:.1%}"
        )

    if alerts:
        send_alerts(alerts)
```

______________________________________________________________________

## Testing

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Metrics Aggregation Guide](metrics-aggregation.md)

______________________________________________________________________

## Unit Tests

```python
import pytest
from di_effect_core.injector.config import ResolutionMetrics
from di_effect_core.injector.metrics import MetricsAggregator


def test_aggregator_percentiles():
    """Verify percentile calculation."""
    aggregator = MetricsAggregator()

    # Record 100 metrics with known distribution
    for i in range(100):
        metrics = ResolutionMetrics(
            resolution_time_ms=float(i + 1),
            cache_hits=0,
            cache_misses=1,
            dependencies_resolved=1,
            compilation_time_ms=0.0,
        )
        aggregator.record(metrics)

    summary = aggregator.summary()

    # Verify percentiles
    assert summary.p50_resolution_time_ms == pytest.approx(50.5, rel=1e-2)
    assert summary.p95_resolution_time_ms == pytest.approx(95.05, rel=1e-2)
    assert summary.p99_resolution_time_ms == pytest.approx(99.01, rel=1e-2)
```

### Integration Tests

```python
def test_batch_resolution_metrics(injector):
    """Verify metrics aggregation for batch resolution."""
    aggregator = MetricsAggregator()
    services = [ServiceA, ServiceB, ServiceC]

    for service_type in services:
        instance, metrics = injector.resolve_with_metrics(service_type)
        aggregator.record(metrics)

    summary = aggregator.summary()

    assert summary.total_operations == 3
    assert summary.avg_resolution_time_ms > 0
    assert 0.0 <= summary.avg_cache_hit_rate <= 1.0
```

______________________________________________________________________

## Performance Considerations

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Metrics Aggregation Guide](metrics-aggregation.md)

______________________________________________________________________

## Memory Usage

Each `ResolutionMetrics` consumes ~100 bytes. For 1,000 metrics:

```python
aggregator = MetricsAggregator()
## Memory: ~100KB for 1,000 metrics
```

**Recommendation**: Reset aggregator periodically (e.g., every minute) to bound memory.

### Computation Cost

`summary()` computation is O(n log n) due to sorting for percentiles:

- 100 metrics: ~0.1ms
- 1,000 metrics: ~1ms
- 10,000 metrics: ~10ms

**Recommendation**: Call `summary()` infrequently (e.g., once per time window).

______________________________________________________________________

## See Also

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Metrics Aggregation Guide](metrics-aggregation.md)
- [Resource Limits Tuning Guide](resource-limits-tuning.md)
- ResolutionMetrics API:
  [`packages/di-effect-core/src/di_effect_core/injector/config.py`](../../../packages/di-effect-core/src/di_effect_core/injector/config.py)
- MetricsAggregator implementation:
  [`packages/di-effect-core/src/di_effect_core/injector/metrics.py`](../../../packages/di-effect-core/src/di_effect_core/injector/metrics.py)
