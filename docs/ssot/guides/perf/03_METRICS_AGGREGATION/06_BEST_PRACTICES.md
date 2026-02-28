# Best Practices

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../03_METRICS_AGGREGATION.md](../03_METRICS_AGGREGATION.md)

### 1. Aggregate at Appropriate Scope

Choose aggregation scope based on analysis goals:

```python
# Application startup (one-time)
startup_aggregator = MetricsAggregator()

# Per-request (request-scoped)
request_aggregator = MetricsAggregator()

# Per-minute (time-windowed)
minute_aggregator = MetricsAggregator()
```

### 2. Reset Periodically for Time-Windowed Analysis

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

### 3. Export to Monitoring Systems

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

### 4. Alert on Anomalies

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

---
